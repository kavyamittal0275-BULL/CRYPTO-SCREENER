"""Pydantic v2 contracts for API responses, ML outputs, Gemini reasoning, and Risk Sizing."""

from datetime import datetime
from typing import Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class CandleBar(BaseModel):
    time: int  # Unix epoch seconds for TradingView Lightweight Charts
    open: float
    high: float
    low: float
    close: float
    volume: float
    ema_20: Optional[float] = None
    ema_50: Optional[float] = None
    ema_200: Optional[float] = None


class QuantilePoint(BaseModel):
    """Single future step in the P10/P50/P90 price trajectory cone."""

    day_offset: int
    time: int
    p10: float
    p50: float
    p90: float


class HorizonForecast(BaseModel):
    """Prediction metrics for a specific trading horizon (7D or 15D)."""

    horizon_days: Literal[7, 15]
    upside_probability: float = Field(..., ge=0.0, le=1.0)
    target_return_pct: float
    max_drawdown_pct: float
    p10_price: float
    p50_price: float
    p90_price: float
    expected_return_p50_pct: float


class TimeframeSignalSummary(BaseModel):
    timeframe: Literal["4h", "1d", "3d"]
    bbw_percentile_90d: float
    kc_squeeze_on: bool
    rvol_20d: float
    obv_bullish_div: bool
    cmf_20: float
    ema_stack_aligned: bool
    macd_hist: float
    macd_expanding: bool
    adx_14: float
    plus_di: float
    minus_di: float
    rsi_14: float
    atr_14: float
    atr_pct: float
    alpha_btc_7d: float
    alpha_btc_14d: float
    alpha_eth_7d: float


class DerivativesSnapshot(BaseModel):
    open_interest_usd: float
    oi_change_24h_pct: float
    oi_change_7d_pct: float
    funding_rate_pct: float  # e.g., -0.008 means -0.008% per 8h
    short_squeeze_setup: bool


class TradeLevels(BaseModel):
    entry_zone_low: float
    entry_zone_high: float
    stop_loss: float
    take_profit_7d: float
    take_profit_15d: float
    risk_reward_7d: float
    risk_reward_15d: float
    support_zones: List[float]
    resistance_zones: List[float]


class GeminiTradeThesis(BaseModel):
    """Structured JSON output returned by the Gemini LLM Reasoning Layer."""

    symbol: str
    market_regime: Literal[
        "Risk-On Expansion",
        "Volatility Compression",
        "Rotation / Altseason",
        "Neutral Chop",
        "Risk-Off Deleveraging",
    ]
    conviction_tier: Literal["Tier-1 High Conviction", "Tier-2 Tactical", "Watchlist Only"]
    executive_summary: str
    bull_case_catalysts: List[str]
    invalidation_risks: List[str]
    execution_plan: str
    sentiment_alignment_score: int = Field(..., ge=0, le=100)
    generated_at: datetime


class BreakoutCandidate(BaseModel):
    """Unified ranked candidate returned by Scanner & Predictor."""

    rank: int
    symbol: str
    base_asset: str
    exchange: str
    market_type: Literal["spot", "swap"]
    price: float
    change_24h_pct: float
    volume_24h_usd: float

    # Composite Confluence Score (0-100): 50% ML + 30% Tech + 20% Deriv/Vol
    confluence_score: float = Field(..., ge=0.0, le=100.0)
    ml_component_score: float = Field(..., ge=0.0, le=100.0)
    technical_component_score: float = Field(..., ge=0.0, le=100.0)
    derivatives_component_score: float = Field(..., ge=0.0, le=100.0)

    forecast_7d: HorizonForecast
    forecast_15d: HorizonForecast
    trajectory_cone: List[QuantilePoint]

    levels: TradeLevels
    derivatives: DerivativesSnapshot
    timeframe_signals: Dict[Literal["4h", "1d", "3d"], TimeframeSignalSummary]
    catalysts: List[str]
    thesis: Optional[GeminiTradeThesis] = None


class ScreenerScanResponse(BaseModel):
    scan_id: str
    scanned_at: datetime
    universe_scanned: int
    liquid_pairs_count: int
    market_regime: str
    btc_price: float
    eth_price: float
    candidates: List[BreakoutCandidate]


class ChartSeriesResponse(BaseModel):
    symbol: str
    exchange: str
    timeframe: Literal["4h", "1d", "3d"]
    candles: List[CandleBar]
    trajectory_cone: List[QuantilePoint]
    levels: TradeLevels


class RiskCalculationRequest(BaseModel):
    account_equity_usd: float = Field(..., gt=0)
    risk_per_trade_pct: float = Field(..., ge=0.25, le=5.0)
    entry_price: float = Field(..., gt=0)
    stop_loss_price: float = Field(..., gt=0)
    take_profit_price: float = Field(..., gt=0)
    leverage: float = Field(default=1.0, ge=1.0, le=20.0)


class RiskCalculationResponse(BaseModel):
    risk_amount_usd: float
    stop_distance_pct: float
    position_size_units: float
    position_notional_usd: float
    required_margin_usd: float
    reward_risk_ratio: float
    projected_profit_usd: float
    liquidation_warning: bool
