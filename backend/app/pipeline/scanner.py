"""Market Scanner Worker (`scanner.py`): fetches 1,000+ crypto pairs via CCXT, computes 4H/1D/3D features, and ranks Top 20."""

from __future__ import annotations

import argparse
import asyncio
from datetime import datetime, timezone
import json
from typing import Dict, List, Optional
import uuid

import pandas as pd
import redis.asyncio as aioredis
import structlog

from app.config import get_settings
from app.core.celery_app import celery_app
from app.core.database import session_scope
from app.llm.gemini_reasoner import GeminiThesisGenerator
from app.ml.predictor import BreakoutPredictor
from app.models.orm import BreakoutCandidateRecord
from app.models.schemas import (
    BreakoutCandidate,
    DerivativesSnapshot,
    ScreenerScanResponse,
    TimeframeSignalSummary,
)
from app.pipeline.features import QuantitativeFeatureEngine
from app.pipeline.ingestion import LiquidInstrument, MultiExchangeIngestor

logger = structlog.get_logger(__name__)

LATEST_SCAN_REDIS_KEY = "crypto_quant:latest_scan_v1"


class MarketScannerWorker:
    """
    End-to-end quantitative market scanner:
      1. Discovers 1,000+ spot & perp markets across Binance, Bybit, Coinbase, Kraken.
      2. Filters out illiquid pairs (< $2M 24h quote volume).
      3. Pulls BTC/USDT & ETH/USDT benchmarks across 4H, 1D, 3D.
      4. Computes multi-timeframe features + OI/Funding telemetry.
      5. Runs Dual-Horizon ML inference (`BreakoutPredictor`) and ranks Top 20 candidates.
      6. Generates Gemini AI structured theses for Top 10 Watchlist candidates.
      7. Persists snapshot to TimescaleDB and caches in Redis.
    """

    def __init__(
        self,
        max_pairs: Optional[int] = None,
        top_n: Optional[int] = None,
        with_gemini_top_k: int = 10,
    ) -> None:
        settings = get_settings()
        self.max_pairs = max_pairs or settings.MAX_SCAN_PAIRS
        self.top_n = top_n or settings.TOP_CANDIDATES_LIMIT
        self.with_gemini_top_k = with_gemini_top_k
        self.feature_engine = QuantitativeFeatureEngine()
        self.predictor = BreakoutPredictor()
        self.thesis_gen = GeminiThesisGenerator()
        self.redis_url = settings.REDIS_URL

    async def run_scan(
        self,
        trigger_timeframe: str = "4h",
        persist_db: bool = True,
        cache_redis: bool = True,
    ) -> ScreenerScanResponse:
        """Execute a full asynchronous multi-exchange market scan."""
        scan_id = str(uuid.uuid4())
        scanned_at = datetime.now(timezone.utc)

        async with MultiExchangeIngestor() as ingestor:
            raw_count, universe = await ingestor.discover_liquid_universe(
                max_pairs=self.max_pairs
            )
            btc_dfs, eth_dfs = await self._fetch_benchmarks(ingestor)
            btc_price = self._extract_latest_price(btc_dfs.get("1d"))
            eth_price = self._extract_latest_price(eth_dfs.get("1d"))

            # Pre-screen universe concurrently
            scored_candidates = await self._evaluate_universe(
                ingestor=ingestor,
                universe=universe,
                btc_dfs=btc_dfs,
                eth_dfs=eth_dfs,
                scanned_at=scanned_at,
            )

        # Rank top N candidates by composite Confluence Score
        ranked = sorted(
            scored_candidates, key=lambda c: c.confluence_score, reverse=True
        )[: self.top_n]
        for idx, cand in enumerate(ranked, start=1):
            cand.rank = idx

        market_regime = self._infer_market_regime(ranked)

        # Enrich Top 10 watchlist with Gemini structured trade theses
        if ranked:
            thesis_tasks = [
                self.thesis_gen.generate_thesis(cand, market_regime_hint=market_regime)
                for cand in ranked[: self.with_gemini_top_k]
            ]
            theses = await asyncio.gather(*thesis_tasks, return_exceptions=True)
            for cand, thesis in zip(ranked[: self.with_gemini_top_k], theses):
                if not isinstance(thesis, Exception):
                    cand.thesis = thesis

        response = ScreenerScanResponse(
            scan_id=scan_id,
            scanned_at=scanned_at,
            universe_scanned=raw_count,
            liquid_pairs_count=len(universe),
            market_regime=market_regime,
            btc_price=btc_price,
            eth_price=eth_price,
            candidates=ranked,
        )

        if persist_db and ranked:
            await self._persist_results(response)
        if cache_redis:
            await self._cache_latest_scan(response)

        logger.info(
            "market_scan_completed",
            scan_id=scan_id,
            trigger_timeframe=trigger_timeframe,
            raw_markets=raw_count,
            liquid_pairs=len(universe),
            top_candidates=len(ranked),
        )
        return response

    async def _fetch_benchmarks(
        self, ingestor: MultiExchangeIngestor
    ) -> tuple[Dict[str, pd.DataFrame], Dict[str, pd.DataFrame]]:
        btc_dfs = await ingestor.fetch_multi_timeframe_ohlcv("binance", "BTC/USDT")
        eth_dfs = await ingestor.fetch_multi_timeframe_ohlcv("binance", "ETH/USDT")
        return btc_dfs, eth_dfs

    async def _evaluate_universe(
        self,
        ingestor: MultiExchangeIngestor,
        universe: List[LiquidInstrument],
        btc_dfs: Dict[str, pd.DataFrame],
        eth_dfs: Dict[str, pd.DataFrame],
        scanned_at: datetime,
    ) -> List[BreakoutCandidate]:
        async def _eval_one(inst: LiquidInstrument) -> Optional[BreakoutCandidate]:
            try:
                ohlcv_map = await ingestor.fetch_multi_timeframe_ohlcv(
                    inst.exchange, inst.symbol, ["4h", "1d", "3d"]
                )
                if "1d" not in ohlcv_map or len(ohlcv_map["1d"]) < 60:
                    return None

                featured_by_tf: Dict[str, pd.DataFrame] = {}
                latest_by_tf: Dict[str, pd.Series] = {}
                tf_summaries: Dict[str, TimeframeSignalSummary] = {}

                for tf, df in ohlcv_map.items():
                    feat_df = self.feature_engine.compute_timeframe_features(
                        df=df,
                        timeframe=tf,
                        btc_df=btc_dfs.get(tf),
                        eth_df=eth_dfs.get(tf),
                    )
                    if feat_df.empty:
                        continue
                    featured_by_tf[tf] = feat_df
                    latest = feat_df.iloc[-1]
                    latest_by_tf[tf] = latest
                    tf_summaries[tf] = self._build_tf_summary(tf, latest)

                if "1d" not in latest_by_tf:
                    return None

                deriv_telemetry = None
                if inst.market_type == "swap":
                    deriv_telemetry = await ingestor.fetch_derivatives_telemetry(
                        inst.exchange, inst.symbol
                    )

                oi_usd = deriv_telemetry.open_interest_usd if deriv_telemetry else 0.0
                oi_24h = deriv_telemetry.oi_change_24h_pct if deriv_telemetry else 0.0
                oi_7d = deriv_telemetry.oi_change_7d_pct if deriv_telemetry else 0.0
                funding = deriv_telemetry.funding_rate_pct if deriv_telemetry else 0.0

                prediction = self.predictor.predict_candidate(
                    latest_by_tf=latest_by_tf,
                    df_1d=featured_by_tf["1d"],
                    oi_24h_pct=oi_24h,
                    oi_7d_pct=oi_7d,
                    funding_rate_pct=funding,
                    reference_time=scanned_at,
                )

                return BreakoutCandidate(
                    rank=0,
                    symbol=inst.symbol,
                    base_asset=inst.base_asset,
                    exchange=inst.exchange,
                    market_type=inst.market_type,  # type: ignore[arg-type]
                    price=inst.last_price,
                    change_24h_pct=round(inst.change_24h_pct, 2),
                    volume_24h_usd=round(inst.quote_volume_24h, 2),
                    confluence_score=prediction.confluence_score,
                    ml_component_score=prediction.ml_component_score,
                    technical_component_score=prediction.technical_component_score,
                    derivatives_component_score=prediction.derivatives_component_score,
                    forecast_7d=prediction.forecast_7d,
                    forecast_15d=prediction.forecast_15d,
                    trajectory_cone=prediction.trajectory_cone,
                    levels=prediction.levels,
                    derivatives=DerivativesSnapshot(
                        open_interest_usd=round(oi_usd, 2),
                        oi_change_24h_pct=oi_24h,
                        oi_change_7d_pct=oi_7d,
                        funding_rate_pct=funding,
                        short_squeeze_setup=(max(oi_24h, oi_7d) >= 15.0 and funding <= 0.01),
                    ),
                    timeframe_signals=tf_summaries,  # type: ignore[arg-type]
                    catalysts=prediction.catalysts,
                )
            except Exception as exc:
                logger.debug("candidate_eval_failed", symbol=inst.symbol, error=str(exc))
                return None

        results = await asyncio.gather(*(_eval_one(inst) for inst in universe))
        return [c for c in results if c is not None]

    @staticmethod
    def _build_tf_summary(tf: str, row: pd.Series) -> TimeframeSignalSummary:
        return TimeframeSignalSummary(
            timeframe=tf,  # type: ignore[arg-type]
            bbw_percentile_90d=round(float(row.get("bbw_percentile_90d", 50.0)), 2),
            kc_squeeze_on=bool(row.get("kc_squeeze_on", False)),
            rvol_20d=round(float(row.get("rvol_20d", 1.0)), 2),
            obv_bullish_div=bool(row.get("obv_bullish_div", False)),
            cmf_20=round(float(row.get("cmf_20", 0.0)), 3),
            ema_stack_aligned=bool(row.get("ema_stack_aligned", False)),
            macd_hist=round(float(row.get("macd_hist", 0.0)), 6),
            macd_expanding=bool(row.get("macd_expanding", False)),
            adx_14=round(float(row.get("adx_14", 15.0)), 2),
            plus_di=round(float(row.get("plus_di", 20.0)), 2),
            minus_di=round(float(row.get("minus_di", 20.0)), 2),
            rsi_14=round(float(row.get("rsi_14", 50.0)), 2),
            atr_14=round(float(row.get("atr_14", 0.0)), 6),
            atr_pct=round(float(row.get("atr_pct", 0.0)), 2),
            alpha_btc_7d=round(float(row.get("alpha_btc_7d", 0.0)), 2),
            alpha_btc_14d=round(float(row.get("alpha_btc_14d", 0.0)), 2),
            alpha_eth_7d=round(float(row.get("alpha_eth_7d", 0.0)), 2),
        )

    @staticmethod
    def _extract_latest_price(df: Optional[pd.DataFrame]) -> float:
        if df is None or df.empty:
            return 0.0
        return float(df["close"].iloc[-1])

    @staticmethod
    def _infer_market_regime(candidates: List[BreakoutCandidate]) -> str:
        if not candidates:
            return "Neutral Chop"
        squeeze_ratio = sum(
            1
            for c in candidates
            if c.timeframe_signals.get("1d") and c.timeframe_signals["1d"].kc_squeeze_on
        ) / len(candidates)
        avg_alpha = sum(
            c.timeframe_signals["1d"].alpha_btc_7d
            for c in candidates
            if "1d" in c.timeframe_signals
        ) / max(1, len(candidates))

        if squeeze_ratio >= 0.45:
            return "Volatility Compression"
        if avg_alpha >= 6.0:
            return "Rotation / Altseason"
        if candidates[0].confluence_score >= 75.0:
            return "Risk-On Expansion"
        return "Neutral Chop"

    async def _persist_results(self, scan: ScreenerScanResponse) -> None:
        try:
            async with session_scope() as session:
                scan_uuid = uuid.UUID(scan.scan_id)
                for cand in scan.candidates:
                    record = BreakoutCandidateRecord(
                        scan_id=scan_uuid,
                        scanned_at=scan.scanned_at,
                        symbol=cand.symbol,
                        exchange=cand.exchange,
                        market_type=cand.market_type,
                        price=cand.price,
                        volume_24h_usd=cand.volume_24h_usd,
                        confluence_score=cand.confluence_score,
                        ml_score=cand.ml_component_score,
                        technical_score=cand.technical_component_score,
                        derivatives_score=cand.derivatives_component_score,
                        prob_7d_breakout=cand.forecast_7d.upside_probability,
                        prob_15d_breakout=cand.forecast_15d.upside_probability,
                        entry_zone_low=cand.levels.entry_zone_low,
                        entry_zone_high=cand.levels.entry_zone_high,
                        stop_loss=cand.levels.stop_loss,
                        take_profit_7d=cand.levels.take_profit_7d,
                        take_profit_15d=cand.levels.take_profit_15d,
                        risk_reward_7d=cand.levels.risk_reward_7d,
                        risk_reward_15d=cand.levels.risk_reward_15d,
                        forecast_cones=[p.model_dump() for p in cand.trajectory_cone],
                        catalysts=cand.catalysts,
                        metrics_snapshot={
                            "derivatives": cand.derivatives.model_dump(),
                            "timeframe_signals": {
                                k: v.model_dump() for k, v in cand.timeframe_signals.items()
                            },
                        },
                        gemini_thesis=cand.thesis.model_dump(mode="json") if cand.thesis else None,
                    )
                    session.add(record)
        except Exception as exc:
            logger.warning("timescaledb_persist_skipped", error=str(exc))

    async def _cache_latest_scan(self, scan: ScreenerScanResponse) -> None:
        try:
            client = aioredis.from_url(self.redis_url, decode_responses=True)
            await client.set(
                LATEST_SCAN_REDIS_KEY,
                scan.model_dump_json(),
                ex=60 * 60 * 6,
            )
            await client.aclose()
        except Exception as exc:
            logger.warning("redis_cache_skipped", error=str(exc))


@celery_app.task(name="app.pipeline.scanner.run_scheduled_market_scan")
def run_scheduled_market_scan(trigger_timeframe: str = "4h") -> Dict[str, object]:
    """Celery task invoked on 4H/1D candle closes."""
    worker = MarketScannerWorker()
    result = asyncio.run(worker.run_scan(trigger_timeframe=trigger_timeframe))
    return {
        "scan_id": result.scan_id,
        "scanned_at": result.scanned_at.isoformat(),
        "universe_scanned": result.universe_scanned,
        "liquid_pairs_count": result.liquid_pairs_count,
        "top_candidates": len(result.candidates),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run CryptoQuant Multi-Exchange Breakout Scanner")
    parser.add_argument("--limit", type=int, default=1200, help="Max liquid pairs to scan")
    parser.add_argument("--top-n", type=int, default=20, help="Top N ranked candidates")
    parser.add_argument("--no-db", action="store_true", help="Skip TimescaleDB persistence")
    args = parser.parse_args()

    worker = MarketScannerWorker(max_pairs=args.limit, top_n=args.top_n)
    res = asyncio.run(worker.run_scan(persist_db=not args.no_db))
    print(
        json.dumps(
            {
                "scan_id": res.scan_id,
                "universe_scanned": res.universe_scanned,
                "liquid_pairs": res.liquid_pairs_count,
                "top_5": [
                    {
                        "rank": c.rank,
                        "symbol": c.symbol,
                        "confluence": c.confluence_score,
                        "p7d": c.forecast_7d.upside_probability,
                        "p15d": c.forecast_15d.upside_probability,
                    }
                    for c in res.candidates[:5]
                ],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
