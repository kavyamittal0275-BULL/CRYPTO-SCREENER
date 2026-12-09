import {
  BreakoutCandidate,
  CandleBar,
  ChartSeriesResponse,
  ScreenerScanResponse,
  Timeframe,
} from "@/types/quant";

interface SeedSpec {
  base: string;
  exchange: string;
  marketType: "spot" | "swap";
  price: number;
  change24h: number;
  volume24h: number;
  confluence: number;
  mlScore: number;
  techScore: number;
  derivScore: number;
  prob7d: number;
  prob15d: number;
  bbwPct: number;
  kcSqueeze: boolean;
  rvol: number;
  obvDiv: boolean;
  cmf: number;
  rsi: number;
  adx: number;
  alphaBtc7d: number;
  alphaBtc14d: number;
  alphaEth7d: number;
  oiUsd: number;
  oi24h: number;
  oi7d: number;
  funding: number;
  catalysts: string[];
  thesisSummary: string;
  executionPlan: string;
}

const SEEDS: SeedSpec[] = [
  {
    base: "SOL",
    exchange: "binance",
    marketType: "swap",
    price: 214.8,
    change24h: 3.45,
    volume24h: 2_840_000_000,
    confluence: 88.4,
    mlScore: 86.2,
    techScore: 91.5,
    derivScore: 89.2,
    prob7d: 0.81,
    prob15d: 0.76,
    bbwPct: 6.4,
    kcSqueeze: true,
    rvol: 2.85,
    obvDiv: true,
    cmf: 0.27,
    rsi: 61.4,
    adx: 28.4,
    alphaBtc7d: 9.8,
    alphaBtc14d: 14.2,
    alphaEth7d: 7.5,
    oiUsd: 1_920_000_000,
    oi24h: 21.4,
    oi7d: 34.8,
    funding: -0.0042,
    catalysts: [
      "1D BBW Squeeze (6.4th pct)",
      "Keltner Channel Compression",
      "RVOL Expansion 2.9x",
      "OBV Bullish Divergence",
      "OI Surge +21.4% w/ -0.004% Funding",
    ],
    thesisSummary:
      "SOL exhibits textbook multi-timeframe volatility coiling (6.4th percentile 90D BBW) backed by aggressive spot-led OBV accumulation (CMF 0.27) and a +21.4% 24h OI expansion with negative perpetual funding (-0.0042%), priming an asymmetric short-squeeze continuation.",
    executionPlan:
      "Stage limit entries across $210.50–$216.00 with structural ATR invalidation at $201.40. Scale 50% at 7D target $241.80 (2.0R+) and trail runner into 15D expansion target $269.50.",
  },
  {
    base: "SUI",
    exchange: "bybit",
    marketType: "swap",
    price: 4.18,
    change24h: 4.9,
    volume24h: 790_000_000,
    confluence: 85.1,
    mlScore: 83.4,
    techScore: 87.2,
    derivScore: 86.2,
    prob7d: 0.78,
    prob15d: 0.74,
    bbwPct: 8.1,
    kcSqueeze: true,
    rvol: 2.62,
    obvDiv: true,
    cmf: 0.24,
    rsi: 63.2,
    adx: 31.1,
    alphaBtc7d: 12.1,
    alphaBtc14d: 18.6,
    alphaEth7d: 10.4,
    oiUsd: 685_000_000,
    oi24h: 26.8,
    oi7d: 42.0,
    funding: -0.0021,
    catalysts: [
      "1D BBW Squeeze (8.1st pct)",
      "4H Volatility Coil",
      "+12.1% 7D Beta-Alpha vs BTC",
      "OI Surge +26.8% w/ -0.002% Funding",
    ],
    thesisSummary:
      "SUI leads Layer-1 beta-adjusted relative strength (+12.1% 7D alpha vs BTC) while maintaining an intact 1D EMA 20/50/200 stack and RSI(14) at 63.2 without overbought exhaustion.",
    executionPlan:
      "Accumulate pullback bids in $4.09–$4.21; invalidate on daily close beneath $3.91. Harvest 7D impulse at $4.72 and trail remaining exposure toward $5.25.",
  },
  {
    base: "AVAX",
    exchange: "binance",
    marketType: "swap",
    price: 46.2,
    change24h: 2.3,
    volume24h: 510_000_000,
    confluence: 82.6,
    mlScore: 80.5,
    techScore: 85.0,
    derivScore: 84.2,
    prob7d: 0.75,
    prob15d: 0.71,
    bbwPct: 9.7,
    kcSqueeze: true,
    rvol: 2.34,
    obvDiv: true,
    cmf: 0.21,
    rsi: 58.6,
    adx: 24.8,
    alphaBtc7d: 6.9,
    alphaBtc14d: 11.4,
    alphaEth7d: 5.1,
    oiUsd: 490_000_000,
    oi24h: 17.5,
    oi7d: 29.1,
    funding: 0.0034,
    catalysts: [
      "1D BBW Squeeze (9.7th pct)",
      "Keltner Channel Compression",
      "1D EMA 20/50/200 Bull Stack",
      "OI Surge +17.5% w/ +0.003% Funding",
    ],
    thesisSummary:
      "AVAX compresses below horizontal multi-week resistance with RVOL at 2.34x and balanced perpetual funding (+0.0034%), signaling institutional absorption prior to range expansion.",
    executionPlan:
      "Enter $45.30–$46.45 with stop at $43.25. Target $52.10 on 7D breakout and $58.20 across the 15D trajectory.",
  },
  {
    base: "TAO",
    exchange: "bybit",
    marketType: "swap",
    price: 584.5,
    change24h: 5.12,
    volume24h: 345_000_000,
    confluence: 80.9,
    mlScore: 79.1,
    techScore: 84.4,
    derivScore: 80.1,
    prob7d: 0.73,
    prob15d: 0.72,
    bbwPct: 11.2,
    kcSqueeze: true,
    rvol: 2.41,
    obvDiv: false,
    cmf: 0.19,
    rsi: 64.5,
    adx: 27.6,
    alphaBtc7d: 11.3,
    alphaBtc14d: 16.0,
    alphaEth7d: 9.1,
    oiUsd: 275_000_000,
    oi24h: 19.2,
    oi7d: 25.4,
    funding: -0.0065,
    catalysts: [
      "1D BBW Squeeze (11.2th pct)",
      "RVOL Expansion 2.4x",
      "+11.3% 7D Beta-Alpha vs BTC",
      "Negative Funding (-0.007%) Short-Squeeze Bias",
    ],
    thesisSummary:
      "TAO displays persistent AI-sector leadership (+11.3% alpha vs BTC) with expanding MACD histogram and negative perp funding (-0.0065%) fueling upside squeeze dynamics.",
    executionPlan:
      "Bid $572.00–$587.00; stop-loss $545.00. First take-profit at $658.00 (7D) and runner target $735.00 (15D).",
  },
  {
    base: "LINK",
    exchange: "coinbase",
    marketType: "spot",
    price: 25.4,
    change24h: 1.85,
    volume24h: 620_000_000,
    confluence: 79.2,
    mlScore: 77.8,
    techScore: 82.0,
    derivScore: 78.5,
    prob7d: 0.72,
    prob15d: 0.68,
    bbwPct: 10.4,
    kcSqueeze: true,
    rvol: 2.15,
    obvDiv: true,
    cmf: 0.23,
    rsi: 59.1,
    adx: 22.9,
    alphaBtc7d: 5.8,
    alphaBtc14d: 9.4,
    alphaEth7d: 4.3,
    oiUsd: 410_000_000,
    oi24h: 15.6,
    oi7d: 21.8,
    funding: 0.0052,
    catalysts: [
      "1D BBW Squeeze (10.4th pct)",
      "OBV Bullish Divergence",
      "Strong Accumulation CMF 0.23",
      "1D EMA 20/50/200 Bull Stack",
    ],
    thesisSummary:
      "Coinbase spot demand drives a stealth OBV divergence on LINK while 90D BBW sits at the 10.4th percentile, pointing to an imminent spot-led range breakout.",
    executionPlan:
      "Accumulate $24.95–$25.55; invalidation below $23.80. Take profit at $28.60 (7D) and $31.90 (15D).",
  },
  {
    base: "PENDLE",
    exchange: "binance",
    marketType: "swap",
    price: 6.42,
    change24h: 3.1,
    volume24h: 168_000_000,
    confluence: 77.5,
    mlScore: 75.4,
    techScore: 79.8,
    derivScore: 79.2,
    prob7d: 0.70,
    prob15d: 0.69,
    bbwPct: 12.6,
    kcSqueeze: true,
    rvol: 2.28,
    obvDiv: true,
    cmf: 0.18,
    rsi: 60.8,
    adx: 25.1,
    alphaBtc7d: 8.4,
    alphaBtc14d: 13.7,
    alphaEth7d: 6.2,
    oiUsd: 142_000_000,
    oi24h: 18.4,
    oi7d: 31.2,
    funding: -0.0018,
    catalysts: [
      "1D BBW Squeeze (12.6th pct)",
      "RVOL Expansion 2.3x",
      "ADX 25.1 (+DI > -DI)",
      "OI Surge +18.4% w/ -0.002% Funding",
    ],
    thesisSummary:
      "PENDLE pairs DeFi yield momentum with a 4H/1D Keltner squeeze and +18.4% OI build at negative funding, creating favorable 2.4:1+ risk-adjusted upside.",
    executionPlan:
      "Scale $6.29–$6.45; stop at $5.98. Targets $7.24 (7D) and $8.08 (15D).",
  },
  {
    base: "NEAR",
    exchange: "binance",
    marketType: "swap",
    price: 7.35,
    change24h: 1.9,
    volume24h: 410_000_000,
    confluence: 75.8,
    mlScore: 74.1,
    techScore: 78.6,
    derivScore: 75.8,
    prob7d: 0.69,
    prob15d: 0.65,
    bbwPct: 13.1,
    kcSqueeze: true,
    rvol: 2.08,
    obvDiv: false,
    cmf: 0.17,
    rsi: 57.4,
    adx: 23.4,
    alphaBtc7d: 4.9,
    alphaBtc14d: 8.2,
    alphaEth7d: 3.7,
    oiUsd: 315_000_000,
    oi24h: 16.1,
    oi7d: 22.0,
    funding: 0.004,
    catalysts: [
      "1D BBW Squeeze (13.1st pct)",
      "1D EMA 20/50/200 Bull Stack",
      "Strong Accumulation CMF 0.17",
    ],
    thesisSummary:
      "NEAR holds cleanly above its aligned EMA ribbon with CMF > 0.17 and steady OI expansion, positioning for a measured 7D breakout toward multi-month highs.",
    executionPlan:
      "Enter $7.21–$7.39; stop-loss $6.86. Targets $8.28 (7D) and $9.22 (15D).",
  },
  {
    base: "INJ",
    exchange: "bybit",
    marketType: "swap",
    price: 31.8,
    change24h: 2.7,
    volume24h: 215_000_000,
    confluence: 74.4,
    mlScore: 72.8,
    techScore: 76.2,
    derivScore: 75.7,
    prob7d: 0.68,
    prob15d: 0.64,
    bbwPct: 11.9,
    kcSqueeze: true,
    rvol: 2.12,
    obvDiv: true,
    cmf: 0.16,
    rsi: 56.8,
    adx: 21.7,
    alphaBtc7d: 5.2,
    alphaBtc14d: 7.9,
    alphaEth7d: 4.0,
    oiUsd: 198_000_000,
    oi24h: 15.8,
    oi7d: 19.6,
    funding: -0.001,
    catalysts: [
      "1D BBW Squeeze (11.9th pct)",
      "OBV Bullish Divergence",
      "OI Surge +15.8% w/ -0.001% Funding",
    ],
    thesisSummary:
      "INJ finishes a tight 14-day volatility contraction with OBV breaking out ahead of price and negative perpetual funding.",
    executionPlan:
      "Bid $31.15–$31.95; stop $29.65. Take profit at $35.80 (7D) and $39.90 (15D).",
  },
  {
    base: "AAVE",
    exchange: "kraken",
    marketType: "spot",
    price: 318.4,
    change24h: 1.6,
    volume24h: 290_000_000,
    confluence: 73.1,
    mlScore: 71.5,
    techScore: 76.9,
    derivScore: 71.4,
    prob7d: 0.66,
    prob15d: 0.63,
    bbwPct: 14.0,
    kcSqueeze: true,
    rvol: 2.02,
    obvDiv: true,
    cmf: 0.2,
    rsi: 62.1,
    adx: 26.2,
    alphaBtc7d: 6.4,
    alphaBtc14d: 11.1,
    alphaEth7d: 5.6,
    oiUsd: 260_000_000,
    oi24h: 11.4,
    oi7d: 18.9,
    funding: 0.0068,
    catalysts: [
      "1D BBW Squeeze (14.0th pct)",
      "Strong Accumulation CMF 0.20",
      "1D EMA 20/50/200 Bull Stack",
    ],
    thesisSummary:
      "Institutional spot inflows on Kraken and Coinbase keep AAVE anchored above rising 20D EMA support with strong CMF accumulation.",
    executionPlan:
      "Enter $312.50–$320.00; stop $298.00. Targets $357.00 (7D) and $398.00 (15D).",
  },
  {
    base: "ARB",
    exchange: "binance",
    marketType: "swap",
    price: 1.18,
    change24h: 2.1,
    volume24h: 390_000_000,
    confluence: 71.6,
    mlScore: 69.8,
    techScore: 73.5,
    derivScore: 73.2,
    prob7d: 0.65,
    prob15d: 0.61,
    bbwPct: 13.8,
    kcSqueeze: true,
    rvol: 2.05,
    obvDiv: false,
    cmf: 0.15,
    rsi: 55.3,
    adx: 21.1,
    alphaBtc7d: 4.1,
    alphaBtc14d: 6.7,
    alphaEth7d: 3.4,
    oiUsd: 305_000_000,
    oi24h: 16.4,
    oi7d: 20.5,
    funding: 0.0021,
    catalysts: [
      "1D BBW Squeeze (13.8th pct)",
      "4H Volatility Coil",
      "OI Surge +16.4% w/ +0.002% Funding",
    ],
    thesisSummary:
      "ARB exits multi-week compression as L2 rotation resumes alongside rising OI and healthy neutral funding.",
    executionPlan:
      "Scale $1.15–$1.19; stop $1.10. Take profit $1.33 (7D) and $1.48 (15D).",
  },
];

const EXTRA_PAIRS = [
  { base: "RENDER", exchange: "binance", price: 9.42, vol: 185_000_000, conf: 70.2, p7: 0.64, p15: 0.60, bbw: 14.5, rvol: 1.92, oi24: 14.2, fund: 0.003 },
  { base: "SEI", exchange: "bybit", price: 0.64, vol: 145_000_000, conf: 69.4, p7: 0.63, p15: 0.59, bbw: 15.2, rvol: 2.04, oi24: 15.4, fund: -0.0015 },
  { base: "TIA", exchange: "binance", price: 7.95, vol: 172_000_000, conf: 68.7, p7: 0.62, p15: 0.58, bbw: 14.9, rvol: 1.88, oi24: 12.8, fund: -0.004 },
  { base: "APT", exchange: "binance", price: 13.4, vol: 260_000_000, conf: 67.9, p7: 0.61, p15: 0.57, bbw: 16.1, rvol: 1.95, oi24: 11.5, fund: 0.005 },
  { base: "FET", exchange: "bybit", price: 1.96, vol: 210_000_000, conf: 67.1, p7: 0.60, p15: 0.56, bbw: 15.8, rvol: 1.84, oi24: 13.7, fund: 0.002 },
  { base: "RUNE", exchange: "binance", price: 6.84, vol: 132_000_000, conf: 66.3, p7: 0.59, p15: 0.55, bbw: 17.2, rvol: 1.79, oi24: 10.9, fund: -0.002 },
  { base: "JUP", exchange: "bybit", price: 1.32, vol: 194_000_000, conf: 65.5, p7: 0.58, p15: 0.54, bbw: 16.7, rvol: 1.81, oi24: 14.6, fund: 0.004 },
  { base: "ONDO", exchange: "coinbase", price: 1.68, vol: 158_000_000, conf: 64.8, p7: 0.58, p15: 0.53, bbw: 18.0, rvol: 1.76, oi24: 9.8, fund: 0.006 },
  { base: "ENA", exchange: "binance", price: 1.09, vol: 245_000_000, conf: 64.0, p7: 0.57, p15: 0.52, bbw: 18.4, rvol: 1.73, oi24: 16.2, fund: -0.003 },
  { base: "WIF", exchange: "bybit", price: 3.12, vol: 430_000_000, conf: 63.2, p7: 0.56, p15: 0.51, bbw: 19.3, rvol: 1.90, oi24: 12.1, fund: 0.008 },
];

function buildCandidateFromSeed(s: SeedSpec, rank: number, nowSec: number): BreakoutCandidate {
  const atr = s.price * 0.042;
  const entryLow = Number((s.price * 0.982).toFixed(4));
  const entryHigh = Number((s.price * 1.006).toFixed(4));
  const stopLoss = Number((s.price * 0.938).toFixed(4));
  const tp7 = Number((s.price * 1.126).toFixed(4));
  const tp15 = Number((s.price * 1.258).toFixed(4));

  const cone = Array.from({ length: 15 }, (_, idx) => {
    const day = idx + 1;
    const mu = day <= 7 ? 0.11 * (day / 7) : 0.11 + 0.12 * ((day - 7) / 8);
    const vol = 0.032 * Math.sqrt(day);
    return {
      day_offset: day,
      time: nowSec + day * 86400,
      p10: Number((s.price * Math.exp(mu - 1.25 * vol)).toFixed(4)),
      p50: Number((s.price * Math.exp(mu)).toFixed(4)),
      p90: Number((s.price * Math.exp(mu + 1.25 * vol)).toFixed(4)),
    };
  });

  const d7 = cone[6];
  const d15 = cone[14];

  const tf1d = {
    timeframe: "1d" as const,
    bbw_percentile_90d: s.bbwPct,
    kc_squeeze_on: s.kcSqueeze,
    rvol_20d: s.rvol,
    obv_bullish_div: s.obvDiv,
    cmf_20: s.cmf,
    ema_stack_aligned: true,
    macd_hist: Number((s.price * 0.006).toFixed(4)),
    macd_expanding: true,
    adx_14: s.adx,
    plus_di: 29.4,
    minus_di: 15.2,
    rsi_14: s.rsi,
    atr_14: Number(atr.toFixed(4)),
    atr_pct: 4.2,
    alpha_btc_7d: s.alphaBtc7d,
    alpha_btc_14d: s.alphaBtc14d,
    alpha_eth_7d: s.alphaEth7d,
  };

  return {
    rank,
    symbol: `${s.base}/USDT`,
    base_asset: s.base,
    exchange: s.exchange,
    market_type: s.marketType,
    price: s.price,
    change_24h_pct: s.change24h,
    volume_24h_usd: s.volume24h,
    confluence_score: s.confluence,
    ml_component_score: s.mlScore,
    technical_component_score: s.techScore,
    derivatives_component_score: s.derivScore,
    forecast_7d: {
      horizon_days: 7,
      upside_probability: s.prob7d,
      target_return_pct: 12.0,
      max_drawdown_pct: -6.0,
      p10_price: d7.p10,
      p50_price: d7.p50,
      p90_price: d7.p90,
      expected_return_p50_pct: Number((((d7.p50 - s.price) / s.price) * 100).toFixed(2)),
    },
    forecast_15d: {
      horizon_days: 15,
      upside_probability: s.prob15d,
      target_return_pct: 25.0,
      max_drawdown_pct: -10.0,
      p10_price: d15.p10,
      p50_price: d15.p50,
      p90_price: d15.p90,
      expected_return_p50_pct: Number((((d15.p50 - s.price) / s.price) * 100).toFixed(2)),
    },
    trajectory_cone: cone,
    levels: {
      entry_zone_low: entryLow,
      entry_zone_high: entryHigh,
      stop_loss: stopLoss,
      take_profit_7d: tp7,
      take_profit_15d: tp15,
      risk_reward_7d: Number(((tp7 - s.price) / (s.price - stopLoss)).toFixed(2)),
      risk_reward_15d: Number(((tp15 - s.price) / (s.price - stopLoss)).toFixed(2)),
      support_zones: [Number((s.price * 0.91).toFixed(4)), Number((s.price * 0.955).toFixed(4))],
      resistance_zones: [Number((s.price * 1.045).toFixed(4)), tp7],
    },
    derivatives: {
      open_interest_usd: s.oiUsd,
      oi_change_24h_pct: s.oi24h,
      oi_change_7d_pct: s.oi7d,
      funding_rate_pct: s.funding,
      short_squeeze_setup: s.oi24h >= 15 && s.funding <= 0.01,
    },
    timeframe_signals: {
      "4h": { ...tf1d, timeframe: "4h", rsi_14: Number((s.rsi - 1.8).toFixed(1)) },
      "1d": tf1d,
      "3d": { ...tf1d, timeframe: "3d", adx_14: Number((s.adx - 2.4).toFixed(1)) },
    },
    catalysts: s.catalysts,
    thesis: {
      symbol: `${s.base}/USDT`,
      market_regime: "Volatility Compression",
      conviction_tier: s.confluence >= 76 ? "Tier-1 High Conviction" : "Tier-2 Tactical",
      executive_summary: s.thesisSummary,
      bull_case_catalysts: s.catalysts.slice(0, 4),
      invalidation_risks: [
        `Daily close below ATR invalidation at $${stopLoss} breaks the compression structure.`,
        "Rapid BTC drawdown > 4% or positive funding overheating above +0.04% per 8h.",
      ],
      execution_plan: s.executionPlan,
      sentiment_alignment_score: Math.min(95, Math.round(s.confluence + 3)),
      generated_at: new Date(nowSec * 1000).toISOString(),
    },
  };
}

export function getDemoScanData(): ScreenerScanResponse {
  const nowSec = Math.floor(Date.now() / 1000);
  const top10 = SEEDS.map((s, idx) => buildCandidateFromSeed(s, idx + 1, nowSec));
  const next10 = EXTRA_PAIRS.map((e, idx) =>
    buildCandidateFromSeed(
      {
        base: e.base,
        exchange: e.exchange,
        marketType: "swap",
        price: e.price,
        change24h: 1.8,
        volume24h: e.vol,
        confluence: e.conf,
        mlScore: e.conf - 1.2,
        techScore: e.conf + 1.5,
        derivScore: e.conf - 0.8,
        prob7d: e.p7,
        prob15d: e.p15,
        bbwPct: e.bbw,
        kcSqueeze: e.bbw < 16,
        rvol: e.rvol,
        obvDiv: idx % 2 === 0,
        cmf: 0.14,
        rsi: 56.2,
        adx: 22.1,
        alphaBtc7d: 3.8,
        alphaBtc14d: 6.4,
        alphaEth7d: 2.9,
        oiUsd: e.vol * 0.72,
        oi24h: e.oi24,
        oi7d: e.oi24 * 1.4,
        funding: e.fund,
        catalysts: [
          `1D BBW Squeeze (${e.bbw}th pct)`,
          `RVOL ${e.rvol}x`,
          `OI 24h +${e.oi24}%`,
        ],
        thesisSummary: `${e.base} is emerging from a multi-week consolidation band with improving relative volume (${e.rvol}x) and constructive derivatives positioning.`,
        executionPlan: `Monitor 4H close above entry trigger with strict ATR stop-loss discipline.`,
      },
      11 + idx,
      nowSec
    )
  );

  return {
    scan_id: "demo-scan-4h-001",
    scanned_at: new Date(nowSec * 1000).toISOString(),
    universe_scanned: 1184,
    liquid_pairs_count: 412,
    market_regime: "Volatility Compression",
    btc_price: 97_420,
    eth_price: 3_485,
    candidates: [...top10, ...next10],
  };
}

export function generateSyntheticChartSeries(
  candidate: BreakoutCandidate,
  timeframe: Timeframe
): ChartSeriesResponse {
  const count = 130;
  const stepSec = timeframe === "4h" ? 14_400 : timeframe === "1d" ? 86_400 : 259_200;
  const latestEnd = Math.floor(Date.now() / 1000);
  const startSec = latestEnd - count * stepSec;

  // Deterministic pseudo-random walk ending cleanly at candidate.price
  let seed = candidate.base_asset
    .split("")
    .reduce((acc, ch) => acc + ch.charCodeAt(0) * 31, 7);
  const nextRand = () => {
    seed = (seed * 1664525 + 1013904223) % 4294967296;
    return seed / 4294967296;
  };

  const rawCloses: number[] = [];
  let px = candidate.price * 0.78;
  for (let i = 0; i < count; i++) {
    const progress = i / (count - 1);
    // Trending accumulation followed by tight squeeze coil in final 18 bars
    const vol = i > count - 18 ? 0.011 : 0.028;
    const drift = progress < 0.72 ? 0.0032 : 0.0005;
    const shock = (nextRand() - 0.48) * vol;
    px = px * (1 + drift + shock);
    rawCloses.push(px);
  }

  // Rescale final close smoothly to exact current price
  const scale = candidate.price / rawCloses[rawCloses.length - 1];
  const closes = rawCloses.map((c) => c * scale);

  const calcEma = (values: number[], period: number): number[] => {
    const k = 2 / (period + 1);
    const out: number[] = [];
    let ema = values[0];
    for (let i = 0; i < values.length; i++) {
      ema = i === 0 ? values[0] : values[i] * k + ema * (1 - k);
      out.push(ema);
    }
    return out;
  };

  const ema20 = calcEma(closes, 20);
  const ema50 = calcEma(closes, 50);
  const ema200 = calcEma(closes, 120);

  const candles: CandleBar[] = closes.map((close, idx) => {
    const prev = idx === 0 ? close * 0.995 : closes[idx - 1];
    const wickScale = idx > count - 18 ? 0.009 : 0.019;
    const open = prev;
    const high = Math.max(open, close) * (1 + nextRand() * wickScale);
    const low = Math.min(open, close) * (1 - nextRand() * wickScale);
    const volBase = candidate.volume_24h_usd / candidate.price / (timeframe === "4h" ? 6 : 1);
    const volSpike = idx === count - 1 ? 2.4 : 0.7 + nextRand() * 0.7;

    return {
      time: startSec + idx * stepSec,
      open: Number(open.toFixed(4)),
      high: Number(high.toFixed(4)),
      low: Number(low.toFixed(4)),
      close: Number(close.toFixed(4)),
      volume: Number((volBase * volSpike).toFixed(2)),
      ema_20: Number(ema20[idx].toFixed(4)),
      ema_50: Number(ema50[idx].toFixed(4)),
      ema_200: Number(ema200[idx].toFixed(4)),
    };
  });

  // Anchor trajectory cone timestamps right after the last candle
  const lastCandleTime = candles[candles.length - 1].time;
  const alignedCone = candidate.trajectory_cone.map((pt) => ({
    ...pt,
    time: lastCandleTime + pt.day_offset * 86_400,
  }));

  return {
    symbol: candidate.symbol,
    exchange: candidate.exchange,
    timeframe,
    candles,
    trajectory_cone: alignedCone,
    levels: candidate.levels,
  };
}
