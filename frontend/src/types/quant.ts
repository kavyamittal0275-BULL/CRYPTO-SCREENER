export type Timeframe = "4h" | "1d" | "3d";

export interface CandleBar {
  time: number; // Unix seconds
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
  ema_20?: number | null;
  ema_50?: number | null;
  ema_200?: number | null;
}

export interface QuantilePoint {
  day_offset: number;
  time: number;
  p10: number;
  p50: number;
  p90: number;
}

export interface HorizonForecast {
  horizon_days: 7 | 15;
  upside_probability: number;
  target_return_pct: number;
  max_drawdown_pct: number;
  p10_price: number;
  p50_price: number;
  p90_price: number;
  expected_return_p50_pct: number;
}

export interface TimeframeSignalSummary {
  timeframe: Timeframe;
  bbw_percentile_90d: number;
  kc_squeeze_on: boolean;
  rvol_20d: number;
  obv_bullish_div: boolean;
  cmf_20: number;
  ema_stack_aligned: boolean;
  macd_hist: number;
  macd_expanding: boolean;
  adx_14: number;
  plus_di: number;
  minus_di: number;
  rsi_14: number;
  atr_14: number;
  atr_pct: number;
  alpha_btc_7d: number;
  alpha_btc_14d: number;
  alpha_eth_7d: number;
}

export interface DerivativesSnapshot {
  open_interest_usd: number;
  oi_change_24h_pct: number;
  oi_change_7d_pct: number;
  funding_rate_pct: number;
  short_squeeze_setup: boolean;
}

export interface TradeLevels {
  entry_zone_low: number;
  entry_zone_high: number;
  stop_loss: number;
  take_profit_7d: number;
  take_profit_15d: number;
  risk_reward_7d: number;
  risk_reward_15d: number;
  support_zones: number[];
  resistance_zones: number[];
}

export interface GeminiTradeThesis {
  symbol: string;
  market_regime:
    | "Risk-On Expansion"
    | "Volatility Compression"
    | "Rotation / Altseason"
    | "Neutral Chop"
    | "Risk-Off Deleveraging";
  conviction_tier: "Tier-1 High Conviction" | "Tier-2 Tactical" | "Watchlist Only";
  executive_summary: string;
  bull_case_catalysts: string[];
  invalidation_risks: string[];
  execution_plan: string;
  sentiment_alignment_score: number;
  generated_at: string;
}

export interface BreakoutCandidate {
  rank: number;
  symbol: string;
  base_asset: string;
  exchange: string;
  market_type: "spot" | "swap";
  price: number;
  change_24h_pct: number;
  volume_24h_usd: number;
  confluence_score: number;
  ml_component_score: number;
  technical_component_score: number;
  derivatives_component_score: number;
  forecast_7d: HorizonForecast;
  forecast_15d: HorizonForecast;
  trajectory_cone: QuantilePoint[];
  levels: TradeLevels;
  derivatives: DerivativesSnapshot;
  timeframe_signals: Partial<Record<Timeframe, TimeframeSignalSummary>>;
  catalysts: string[];
  thesis?: GeminiTradeThesis | null;
}

export interface ScreenerScanResponse {
  scan_id: string;
  scanned_at: string;
  universe_scanned: number;
  liquid_pairs_count: number;
  market_regime: string;
  btc_price: number;
  eth_price: number;
  candidates: BreakoutCandidate[];
}

export interface ChartSeriesResponse {
  symbol: string;
  exchange: string;
  timeframe: Timeframe;
  candles: CandleBar[];
  trajectory_cone: QuantilePoint[];
  levels: TradeLevels;
}

export interface RiskCalculationResponse {
  risk_amount_usd: number;
  stop_distance_pct: number;
  position_size_units: number;
  position_notional_usd: number;
  required_margin_usd: number;
  reward_risk_ratio: number;
  projected_profit_usd: number;
  liquidation_warning: boolean;
}
