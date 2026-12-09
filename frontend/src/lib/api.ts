import {
  BreakoutCandidate,
  ChartSeriesResponse,
  GeminiTradeThesis,
  RiskCalculationResponse,
  ScreenerScanResponse,
  Timeframe,
} from "@/types/quant";
import { generateSyntheticChartSeries, getDemoScanData } from "./mockData";

const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE_URL?.replace(/\/$/, "") || "http://localhost:8000";

export interface FetchResult<T> {
  data: T;
  isLiveBackend: boolean;
}

export async function fetchScreenerCandidates(
  limit = 20
): Promise<FetchResult<ScreenerScanResponse>> {
  try {
    const res = await fetch(`${API_BASE}/api/v1/screener/candidates?limit=${limit}`, {
      cache: "no-store",
      signal: AbortSignal.timeout(3500),
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = (await res.json()) as ScreenerScanResponse;
    return { data, isLiveBackend: true };
  } catch {
    const demo = getDemoScanData();
    demo.candidates = demo.candidates.slice(0, limit);
    return { data: demo, isLiveBackend: false };
  }
}

export async function triggerManualScan(
  maxPairs = 250
): Promise<FetchResult<ScreenerScanResponse>> {
  try {
    const res = await fetch(`${API_BASE}/api/v1/screener/scan?max_pairs=${maxPairs}`, {
      method: "POST",
      signal: AbortSignal.timeout(15000),
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = (await res.json()) as ScreenerScanResponse;
    return { data, isLiveBackend: true };
  } catch {
    return { data: getDemoScanData(), isLiveBackend: false };
  }
}

export async function fetchPairChart(
  candidate: BreakoutCandidate,
  timeframe: Timeframe
): Promise<FetchResult<ChartSeriesResponse>> {
  try {
    const encodedSym = candidate.symbol.replace("/", "-");
    const res = await fetch(
      `${API_BASE}/api/v1/screener/chart/${candidate.exchange}/${encodedSym}?timeframe=${timeframe}`,
      {
        cache: "no-store",
        signal: AbortSignal.timeout(4000),
      }
    );
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = (await res.json()) as ChartSeriesResponse;
    return { data, isLiveBackend: true };
  } catch {
    return {
      data: generateSyntheticChartSeries(candidate, timeframe),
      isLiveBackend: false,
    };
  }
}

export async function requestGeminiThesis(
  candidate: BreakoutCandidate,
  marketRegimeHint: string
): Promise<GeminiTradeThesis> {
  try {
    const res = await fetch(`${API_BASE}/api/v1/thesis/generate`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        candidate,
        market_regime_hint: marketRegimeHint,
      }),
      signal: AbortSignal.timeout(10000),
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return (await res.json()) as GeminiTradeThesis;
  } catch {
    if (candidate.thesis) {
      return {
        ...candidate.thesis,
        generated_at: new Date().toISOString(),
      };
    }
    throw new Error("Thesis unavailable");
  }
}

export function computeLocalRisk(params: {
  accountEquity: number;
  riskPct: number;
  entryPrice: number;
  stopLossPrice: number;
  takeProfitPrice: number;
  leverage: number;
}): RiskCalculationResponse {
  const riskAmount = params.accountEquity * (params.riskPct / 100);
  const stopDist = Math.abs(params.entryPrice - params.stopLossPrice);
  const safeDist = stopDist > 0 ? stopDist : params.entryPrice * 0.01;
  const stopDistPct = (safeDist / params.entryPrice) * 100;
  const units = riskAmount / safeDist;
  const notional = units * params.entryPrice;
  const margin = notional / Math.max(1, params.leverage);
  const rewardDist = Math.abs(params.takeProfitPrice - params.entryPrice);
  const rr = rewardDist / safeDist;
  const profit = units * rewardDist;
  const approxLiqPct = (100 / Math.max(1, params.leverage)) * 0.9;

  return {
    risk_amount_usd: Number(riskAmount.toFixed(2)),
    stop_distance_pct: Number(stopDistPct.toFixed(2)),
    position_size_units: Number(units.toFixed(4)),
    position_notional_usd: Number(notional.toFixed(2)),
    required_margin_usd: Number(margin.toFixed(2)),
    reward_risk_ratio: Number(rr.toFixed(2)),
    projected_profit_usd: Number(profit.toFixed(2)),
    liquidation_warning: params.leverage > 1 && stopDistPct >= approxLiqPct,
  };
}
