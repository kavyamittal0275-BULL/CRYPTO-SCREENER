"""SQLAlchemy ORM models backed by TimescaleDB hypertables."""

from datetime import datetime
from typing import Any, Dict, List
import uuid

from sqlalchemy import Boolean, DateTime, Float, String, text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class OHLCVCandle(Base):
    """Multi-exchange, multi-timeframe OHLCV market data."""

    __tablename__ = "ohlcv_candles"

    time: Mapped[datetime] = mapped_column(DateTime(timezone=True), primary_key=True)
    exchange: Mapped[str] = mapped_column(String(32), primary_key=True)
    symbol: Mapped[str] = mapped_column(String(40), primary_key=True)
    market_type: Mapped[str] = mapped_column(String(16), primary_key=True, default="spot")
    timeframe: Mapped[str] = mapped_column(String(8), primary_key=True)
    open: Mapped[float] = mapped_column(Float, nullable=False)
    high: Mapped[float] = mapped_column(Float, nullable=False)
    low: Mapped[float] = mapped_column(Float, nullable=False)
    close: Mapped[float] = mapped_column(Float, nullable=False)
    volume: Mapped[float] = mapped_column(Float, nullable=False)
    quote_volume: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)


class DerivativesMetric(Base):
    """Perpetual futures Open Interest and Funding Rate snapshots."""

    __tablename__ = "derivatives_metrics"

    time: Mapped[datetime] = mapped_column(DateTime(timezone=True), primary_key=True)
    exchange: Mapped[str] = mapped_column(String(32), primary_key=True)
    symbol: Mapped[str] = mapped_column(String(40), primary_key=True)
    open_interest_usd: Mapped[float] = mapped_column(Float, nullable=False)
    oi_change_24h_pct: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    oi_change_7d_pct: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    funding_rate: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    funding_annualized: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    mark_price: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)


class FeatureSnapshot(Base):
    """Cached multi-timeframe quantitative feature vector."""

    __tablename__ = "feature_snapshots"

    time: Mapped[datetime] = mapped_column(DateTime(timezone=True), primary_key=True)
    symbol: Mapped[str] = mapped_column(String(40), primary_key=True)
    exchange: Mapped[str] = mapped_column(String(32), primary_key=True)
    timeframe: Mapped[str] = mapped_column(String(8), primary_key=True)
    bbw_percentile_90d: Mapped[float | None] = mapped_column(Float)
    kc_squeeze_on: Mapped[bool | None] = mapped_column(Boolean)
    rvol_20d: Mapped[float | None] = mapped_column(Float)
    obv_bullish_div: Mapped[bool | None] = mapped_column(Boolean)
    cmf_20: Mapped[float | None] = mapped_column(Float)
    ema_stack_aligned: Mapped[bool | None] = mapped_column(Boolean)
    macd_hist: Mapped[float | None] = mapped_column(Float)
    adx_14: Mapped[float | None] = mapped_column(Float)
    plus_di: Mapped[float | None] = mapped_column(Float)
    minus_di: Mapped[float | None] = mapped_column(Float)
    rsi_14: Mapped[float | None] = mapped_column(Float)
    alpha_btc_7d: Mapped[float | None] = mapped_column(Float)
    alpha_btc_14d: Mapped[float | None] = mapped_column(Float)
    alpha_eth_7d: Mapped[float | None] = mapped_column(Float)
    atr_14: Mapped[float | None] = mapped_column(Float)
    feature_payload: Mapped[Dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )


class BreakoutCandidateRecord(Base):
    """Ranked breakout candidate snapshot emitted by market scanner."""

    __tablename__ = "breakout_candidates"

    scan_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    scanned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), primary_key=True)
    symbol: Mapped[str] = mapped_column(String(40), primary_key=True)
    exchange: Mapped[str] = mapped_column(String(32), primary_key=True)
    market_type: Mapped[str] = mapped_column(String(16), nullable=False)
    price: Mapped[float] = mapped_column(Float, nullable=False)
    volume_24h_usd: Mapped[float] = mapped_column(Float, nullable=False)
    confluence_score: Mapped[float] = mapped_column(Float, nullable=False)
    ml_score: Mapped[float] = mapped_column(Float, nullable=False)
    technical_score: Mapped[float] = mapped_column(Float, nullable=False)
    derivatives_score: Mapped[float] = mapped_column(Float, nullable=False)
    prob_7d_breakout: Mapped[float] = mapped_column(Float, nullable=False)
    prob_15d_breakout: Mapped[float] = mapped_column(Float, nullable=False)
    entry_zone_low: Mapped[float] = mapped_column(Float, nullable=False)
    entry_zone_high: Mapped[float] = mapped_column(Float, nullable=False)
    stop_loss: Mapped[float] = mapped_column(Float, nullable=False)
    take_profit_7d: Mapped[float] = mapped_column(Float, nullable=False)
    take_profit_15d: Mapped[float] = mapped_column(Float, nullable=False)
    risk_reward_7d: Mapped[float] = mapped_column(Float, nullable=False)
    risk_reward_15d: Mapped[float] = mapped_column(Float, nullable=False)
    forecast_cones: Mapped[Dict[str, Any]] = mapped_column(JSONB, nullable=False)
    catalysts: Mapped[List[str]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    metrics_snapshot: Mapped[Dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    gemini_thesis: Mapped[Dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
