"""Screener endpoints: latest ranked candidates, live on-demand scan, and OHLCV chart series."""

from __future__ import annotations

from typing import Literal, Optional
from fastapi import APIRouter, HTTPException, Query
import redis.asyncio as aioredis

from app.config import get_settings
from app.ml.predictor import BreakoutPredictor
from app.models.schemas import (
    CandleBar,
    ChartSeriesResponse,
    ScreenerScanResponse,
)
from app.pipeline.features import QuantitativeFeatureEngine
from app.pipeline.ingestion import MultiExchangeIngestor
from app.pipeline.scanner import LATEST_SCAN_REDIS_KEY, MarketScannerWorker

router = APIRouter(prefix="/api/v1/screener", tags=["Screener"])


@router.get("/candidates", response_model=ScreenerScanResponse)
async def get_latest_candidates(
    limit: int = Query(default=20, ge=1, le=50),
) -> ScreenerScanResponse:
    """Return latest cached ranked breakout candidates from Redis (or trigger scan)."""
    settings = get_settings()
    try:
        client = aioredis.from_url(settings.REDIS_URL, decode_responses=True)
        cached = await client.get(LATEST_SCAN_REDIS_KEY)
        await client.aclose()
        if cached:
            parsed = ScreenerScanResponse.model_validate_json(cached)
            parsed.candidates = parsed.candidates[:limit]
            return parsed
    except Exception:
        pass

    # Fallback: run a fast top-liquid scan if cache is cold
    worker = MarketScannerWorker(max_pairs=60, top_n=limit, with_gemini_top_k=5)
    return await worker.run_scan(persist_db=False, cache_redis=True)


@router.post("/scan", response_model=ScreenerScanResponse)
async def trigger_market_scan(
    max_pairs: int = Query(default=250, ge=20, le=1500),
    top_n: int = Query(default=20, ge=5, le=50),
) -> ScreenerScanResponse:
    """Trigger an immediate multi-exchange quantitative breakout scan."""
    worker = MarketScannerWorker(max_pairs=max_pairs, top_n=top_n)
    return await worker.run_scan(trigger_timeframe="manual", persist_db=True, cache_redis=True)


@router.get("/chart/{exchange}/{symbol:path}", response_model=ChartSeriesResponse)
async def get_pair_chart_series(
    exchange: str,
    symbol: str,
    timeframe: Literal["4h", "1d", "3d"] = "1d",
    limit: int = Query(default=180, ge=60, le=500),
) -> ChartSeriesResponse:
    """
    Fetch live OHLCV candles with EMA 20/50/200 ribbons, S/R levels,
    and 7D/15D P10/P50/P90 trajectory cone for TradingView Lightweight Charts.
    """
    normalized_symbol = symbol.replace("-", "/")
    engine = QuantitativeFeatureEngine()
    predictor = BreakoutPredictor()

    async with MultiExchangeIngestor(exchanges=[exchange, "binance"]) as ingestor:
        ohlcv_map = await ingestor.fetch_multi_timeframe_ohlcv(
            exchange, normalized_symbol, ["4h", "1d", "3d"]
        )
        if "1d" not in ohlcv_map or timeframe not in ohlcv_map:
            raise HTTPException(
                status_code=404,
                detail=f"OHLCV data unavailable for {normalized_symbol} on {exchange}",
            )

        btc_dfs = await ingestor.fetch_multi_timeframe_ohlcv("binance", "BTC/USDT")
        eth_dfs = await ingestor.fetch_multi_timeframe_ohlcv("binance", "ETH/USDT")
        deriv = await ingestor.fetch_derivatives_telemetry(exchange, normalized_symbol)

    featured_by_tf = {}
    latest_by_tf = {}
    for tf, df in ohlcv_map.items():
        feat_df = engine.compute_timeframe_features(
            df=df, timeframe=tf, btc_df=btc_dfs.get(tf), eth_df=eth_dfs.get(tf)
        )
        if not feat_df.empty:
            featured_by_tf[tf] = feat_df
            latest_by_tf[tf] = feat_df.iloc[-1]

    pred = predictor.predict_candidate(
        latest_by_tf=latest_by_tf,
        df_1d=featured_by_tf["1d"],
        oi_24h_pct=deriv.oi_change_24h_pct if deriv else 0.0,
        oi_7d_pct=deriv.oi_change_7d_pct if deriv else 0.0,
        funding_rate_pct=deriv.funding_rate_pct if deriv else 0.0,
    )

    chart_df = featured_by_tf[timeframe].tail(limit)
    candles = [
        CandleBar(
            time=int(ts.timestamp()),
            open=round(float(row["open"]), 6),
            high=round(float(row["high"]), 6),
            low=round(float(row["low"]), 6),
            close=round(float(row["close"]), 6),
            volume=round(float(row["volume"]), 4),
            ema_20=round(float(row["ema_20"]), 6) if "ema_20" in row else None,
            ema_50=round(float(row["ema_50"]), 6) if "ema_50" in row else None,
            ema_200=round(float(row["ema_200"]), 6) if "ema_200" in row else None,
        )
        for ts, row in chart_df.iterrows()
    ]

    return ChartSeriesResponse(
        symbol=normalized_symbol,
        exchange=exchange,
        timeframe=timeframe,
        candles=candles,
        trajectory_cone=pred.trajectory_cone,
        levels=pred.levels,
    )
