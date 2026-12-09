"""Async CCXT multi-exchange ingestion across Binance, Bybit, Coinbase, and Kraken."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Dict, List, Optional, Tuple

import ccxt.async_support as ccxt_async
import pandas as pd
import structlog

from app.config import get_settings

logger = structlog.get_logger(__name__)


@dataclass(slots=True)
class LiquidInstrument:
    """Normalized liquid spot or perpetual contract passing the $2M 24h volume filter."""

    exchange: str
    symbol: str
    base_asset: str
    quote_asset: str
    market_type: str  # "spot" | "swap"
    last_price: float
    change_24h_pct: float
    quote_volume_24h: float


@dataclass(slots=True)
class DerivativesTelemetry:
    """Open Interest & Funding Rate telemetry for perpetual swaps."""

    symbol: str
    exchange: str
    open_interest_usd: float
    oi_change_24h_pct: float
    oi_change_7d_pct: float
    funding_rate_pct: float  # % per 8h interval
    mark_price: float


class MultiExchangeIngestor:
    """
    Concurrent CCXT ingestion engine supporting Binance, Bybit, Coinbase, and Kraken.
    Handles rate-limit compliance, universe deduplication, and $2M liquidity filtering.
    """

    def __init__(
        self,
        exchanges: Optional[List[str]] = None,
        min_24h_volume_usd: Optional[float] = None,
        concurrency: Optional[int] = None,
    ) -> None:
        settings = get_settings()
        self.exchange_ids = exchanges or settings.ENABLED_EXCHANGES
        self.min_24h_volume_usd = (
            min_24h_volume_usd
            if min_24h_volume_usd is not None
            else settings.MIN_24H_QUOTE_VOLUME_USD
        )
        self.semaphore = asyncio.Semaphore(concurrency or settings.EXCHANGE_CONCURRENCY)
        self._clients: Dict[str, ccxt_async.Exchange] = {}

    async def __aenter__(self) -> "MultiExchangeIngestor":
        await self.connect()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        await self.close()

    async def connect(self) -> None:
        """Instantiate async CCXT clients with rate-limiting enabled."""
        for ex_id in self.exchange_ids:
            cls = getattr(ccxt_async, ex_id, None)
            if cls is None:
                logger.warning("unsupported_exchange_skipped", exchange=ex_id)
                continue
            self._clients[ex_id] = cls(
                {
                    "enableRateLimit": True,
                    "timeout": 20_000,
                    "options": {
                        "adjustForTimeDifference": True,
                    },
                }
            )

    async def close(self) -> None:
        """Gracefully close all exchange HTTP sessions."""
        await asyncio.gather(
            *(client.close() for client in self._clients.values()),
            return_exceptions=True,
        )
        self._clients.clear()

    async def discover_liquid_universe(
        self, max_pairs: int = 1200
    ) -> Tuple[int, List[LiquidInstrument]]:
        """
        Fetch markets and 24h tickers across enabled exchanges.
        Deduplicates by base asset preferring perpetual swaps on deep-liquidity venues,
        and filters out illiquid traps (< $2M 24h quote volume).
        """
        raw_count = 0
        candidates: List[LiquidInstrument] = []
        stable_quotes = {"USDT", "USDC", "USD"}
        excluded_bases = {"USDT", "USDC", "DAI", "FDUSD", "TUSD", "BUSD", "USDE", "EUR"}

        async def _fetch_exchange(ex_id: str, client: ccxt_async.Exchange) -> List[LiquidInstrument]:
            nonlocal raw_count
            async with self.semaphore:
                try:
                    markets = await client.load_markets()
                    tickers = await client.fetch_tickers()
                except Exception as exc:
                    logger.warning("exchange_universe_error", exchange=ex_id, error=str(exc))
                    return []

            found: List[LiquidInstrument] = []
            for sym, market in markets.items():
                if not market.get("active", True):
                    continue
                quote = market.get("quote")
                base = market.get("base")
                if quote not in stable_quotes or base in excluded_bases:
                    continue
                mtype = "swap" if market.get("swap") else ("spot" if market.get("spot") else None)
                if mtype is None:
                    continue

                raw_count += 1
                ticker = tickers.get(sym, {})
                last = float(ticker.get("last") or ticker.get("close") or 0.0)
                quote_vol = float(ticker.get("quoteVolume") or 0.0)
                if quote_vol == 0.0 and last > 0:
                    base_vol = float(ticker.get("baseVolume") or 0.0)
                    quote_vol = base_vol * last

                if last <= 0 or quote_vol < self.min_24h_volume_usd:
                    continue

                pct = float(ticker.get("percentage") or 0.0)
                found.append(
                    LiquidInstrument(
                        exchange=ex_id,
                        symbol=sym,
                        base_asset=str(base),
                        quote_asset=str(quote),
                        market_type=mtype,
                        last_price=last,
                        change_24h_pct=pct,
                        quote_volume_24h=quote_vol,
                    )
                )
            return found

        results = await asyncio.gather(
            *(_fetch_exchange(ex_id, client) for ex_id, client in self._clients.items())
        )
        for batch in results:
            candidates.extend(batch)

        # Deduplicate keeping highest 24h liquidity venue (preferring swap when tied)
        best_by_pair: Dict[str, LiquidInstrument] = {}
        for item in candidates:
            key = f"{item.base_asset}:{item.market_type}"
            prev = best_by_pair.get(key)
            if prev is None or item.quote_volume_24h > prev.quote_volume_24h:
                best_by_pair[key] = item

        deduped = sorted(
            best_by_pair.values(),
            key=lambda x: x.quote_volume_24h,
            reverse=True,
        )[:max_pairs]

        logger.info(
            "universe_discovered",
            raw_markets=raw_count,
            liquid_deduped=len(deduped),
            min_volume_usd=self.min_24h_volume_usd,
        )
        return raw_count, deduped

    async def fetch_ohlcv_df(
        self,
        exchange: str,
        symbol: str,
        timeframe: str,
        limit: int = 260,
    ) -> pd.DataFrame:
        """
        Fetch OHLCV candles via CCXT and return a clean UTC-indexed DataFrame.
        Supports '4h', '1d', and '3d' timeframes (synthesizes 3D from 1D if exchange lacks native 3d).
        """
        client = self._clients.get(exchange)
        if client is None:
            return pd.DataFrame()

        async with self.semaphore:
            try:
                supported = getattr(client, "timeframes", {}) or {}
                if timeframe == "3d" and "3d" not in supported:
                    raw = await client.fetch_ohlcv(symbol, timeframe="1d", limit=min(limit * 3, 900))
                    df_1d = self._ohlcv_to_df(raw)
                    return self.resample_ohlcv(df_1d, "3D")

                raw = await client.fetch_ohlcv(symbol, timeframe=timeframe, limit=limit)
                return self._ohlcv_to_df(raw)
            except Exception as exc:
                logger.debug(
                    "ohlcv_fetch_failed",
                    exchange=exchange,
                    symbol=symbol,
                    timeframe=timeframe,
                    error=str(exc),
                )
                return pd.DataFrame()

    async def fetch_multi_timeframe_ohlcv(
        self,
        exchange: str,
        symbol: str,
        timeframes: Optional[List[str]] = None,
    ) -> Dict[str, pd.DataFrame]:
        """Fetch 4H, 1D, and 3D candles concurrently for a single pair."""
        tfs = timeframes or ["4h", "1d", "3d"]
        dfs = await asyncio.gather(
            *(self.fetch_ohlcv_df(exchange, symbol, tf) for tf in tfs)
        )
        return {tf: df for tf, df in zip(tfs, dfs) if not df.empty}

    async def fetch_derivatives_telemetry(
        self, exchange: str, symbol: str
    ) -> Optional[DerivativesTelemetry]:
        """
        Fetch current Open Interest, historical 24h/7d OI delta, and Funding Rate
        for perpetual swaps (Binance/Bybit).
        """
        client = self._clients.get(exchange)
        if client is None:
            return None

        async with self.semaphore:
            try:
                oi_usd = 0.0
                oi_24h_pct = 0.0
                oi_7d_pct = 0.0
                funding_pct = 0.0
                mark_price = 0.0

                if client.has.get("fetchFundingRate"):
                    fr = await client.fetch_funding_rate(symbol)
                    funding_pct = float(fr.get("fundingRate") or 0.0) * 100.0
                    mark_price = float(fr.get("markPrice") or 0.0)

                if client.has.get("fetchOpenInterest"):
                    oi = await client.fetch_open_interest(symbol)
                    oi_usd = float(
                        oi.get("openInterestValue")
                        or (float(oi.get("openInterestAmount") or 0.0) * mark_price)
                        or 0.0
                    )

                if client.has.get("fetchOpenInterestHistory"):
                    hist = await client.fetch_open_interest_history(
                        symbol, timeframe="1d", limit=8
                    )
                    if hist and len(hist) >= 2:
                        latest = float(
                            hist[-1].get("openInterestValue")
                            or hist[-1].get("openInterestAmount")
                            or 0.0
                        )
                        prev_1d = float(
                            hist[-2].get("openInterestValue")
                            or hist[-2].get("openInterestAmount")
                            or 0.0
                        )
                        prev_7d = float(
                            hist[0].get("openInterestValue")
                            or hist[0].get("openInterestAmount")
                            or 0.0
                        )
                        if prev_1d > 0:
                            oi_24h_pct = ((latest - prev_1d) / prev_1d) * 100.0
                        if prev_7d > 0:
                            oi_7d_pct = ((latest - prev_7d) / prev_7d) * 100.0

                return DerivativesTelemetry(
                    symbol=symbol,
                    exchange=exchange,
                    open_interest_usd=oi_usd,
                    oi_change_24h_pct=round(oi_24h_pct, 2),
                    oi_change_7d_pct=round(oi_7d_pct, 2),
                    funding_rate_pct=round(funding_pct, 5),
                    mark_price=mark_price,
                )
            except Exception as exc:
                logger.debug(
                    "derivatives_fetch_failed",
                    exchange=exchange,
                    symbol=symbol,
                    error=str(exc),
                )
                return None

    @staticmethod
    def _ohlcv_to_df(raw: List[List[float]]) -> pd.DataFrame:
        if not raw:
            return pd.DataFrame()
        df = pd.DataFrame(
            raw, columns=["timestamp", "open", "high", "low", "close", "volume"]
        )
        df["timestamp"] = pd.to_datetime(df["timestamp"], unit="ms", utc=True)
        df = df.drop_duplicates(subset=["timestamp"]).sort_values("timestamp")
        df = df.set_index("timestamp")
        for col in ["open", "high", "low", "close", "volume"]:
            df[col] = df[col].astype(float)
        df["quote_volume"] = df["close"] * df["volume"]
        return df

    @staticmethod
    def resample_ohlcv(df: pd.DataFrame, rule: str = "3D") -> pd.DataFrame:
        """Resample 1D OHLCV DataFrame into higher timeframes (e.g., 3D)."""
        if df.empty:
            return df
        agg = {
            "open": "first",
            "high": "max",
            "low": "min",
            "close": "last",
            "volume": "sum",
            "quote_volume": "sum",
        }
        return df.resample(rule, origin="epoch").agg(agg).dropna(subset=["open", "close"])

    @staticmethod
    def utc_now() -> datetime:
        return datetime.now(timezone.utc)
