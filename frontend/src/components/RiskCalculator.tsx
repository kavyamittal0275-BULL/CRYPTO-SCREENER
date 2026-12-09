"use client";

import { useEffect, useMemo, useState } from "react";
import { AlertTriangle, Calculator, Shield } from "lucide-react";
import { computeLocalRisk } from "@/lib/api";
import { BreakoutCandidate } from "@/types/quant";

interface RiskCalculatorProps {
  candidate: BreakoutCandidate;
}

export function RiskCalculator({ candidate }: RiskCalculatorProps) {
  const [accountEquity, setAccountEquity] = useState<number>(50_000);
  const [riskPct, setRiskPct] = useState<number>(1.5);
  const [targetHorizon, setTargetHorizon] = useState<"7d" | "15d">("15d");
  const [leverage, setLeverage] = useState<number>(2);
  const [entryPrice, setEntryPrice] = useState<number>(candidate.price);
  const [stopLoss, setStopLoss] = useState<number>(candidate.levels.stop_loss);
  const [takeProfit, setTakeProfit] = useState<number>(candidate.levels.take_profit_15d);

  useEffect(() => {
    setEntryPrice(candidate.price);
    setStopLoss(candidate.levels.stop_loss);
    setTakeProfit(
      targetHorizon === "7d"
        ? candidate.levels.take_profit_7d
        : candidate.levels.take_profit_15d
    );
  }, [candidate, targetHorizon]);

  const result = useMemo(
    () =>
      computeLocalRisk({
        accountEquity: Math.max(100, accountEquity),
        riskPct,
        entryPrice: Math.max(0.000001, entryPrice),
        stopLossPrice: Math.max(0.000001, stopLoss),
        takeProfitPrice: Math.max(0.000001, takeProfit),
        leverage,
      }),
    [accountEquity, riskPct, entryPrice, stopLoss, takeProfit, leverage]
  );

  return (
    <div className="rounded-xl border border-slate-800/90 bg-[#0b111d] p-4">
      <div className="mb-3 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Calculator className="h-4 w-4 text-emerald-400" />
          <h3 className="text-sm font-semibold uppercase tracking-wider text-slate-100">
            Risk Management &amp; Sizing Calculator
          </h3>
        </div>
        <span className="inline-flex items-center gap-1 rounded border border-emerald-500/30 bg-emerald-500/10 px-2 py-0.5 text-[10px] font-medium text-emerald-300">
          <Shield className="h-3 w-3" /> 1–2% Rule
        </span>
      </div>

      <div className="space-y-3 text-xs">
        {/* Equity & Risk % */}
        <div className="grid grid-cols-2 gap-2.5">
          <div>
            <label className="mb-1 block text-[11px] text-slate-400">
              Account Equity (USD)
            </label>
            <input
              type="number"
              min={100}
              step={500}
              value={accountEquity}
              onChange={(e) => setAccountEquity(Number(e.target.value) || 0)}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-slate-100 tabular-nums focus:border-cyan-400 focus:outline-none"
            />
          </div>
          <div>
            <label className="mb-1 block text-[11px] text-slate-400">
              Leverage (1x–10x)
            </label>
            <input
              type="number"
              min={1}
              max={20}
              step={0.5}
              value={leverage}
              onChange={(e) => setLeverage(Math.max(1, Number(e.target.value) || 1))}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-slate-100 tabular-nums focus:border-cyan-400 focus:outline-none"
            />
          </div>
        </div>

        {/* 1-2% Account Risk Selector */}
        <div>
          <div className="mb-1 flex items-center justify-between text-[11px]">
            <span className="text-slate-400">Risk Per Trade (% Equity)</span>
            <span className="font-semibold text-emerald-400 tabular-nums">
              {riskPct.toFixed(2)}% (${result.risk_amount_usd.toLocaleString()})
            </span>
          </div>
          <div className="flex items-center gap-2">
            <input
              type="range"
              min={0.5}
              max={2.5}
              step={0.25}
              value={riskPct}
              onChange={(e) => setRiskPct(Number(e.target.value))}
              className="h-1.5 flex-1 cursor-pointer accent-emerald-400"
            />
            {[1.0, 1.5, 2.0].map((preset) => (
              <button
                key={preset}
                type="button"
                onClick={() => setRiskPct(preset)}
                className={`rounded border px-2 py-0.5 text-[11px] font-medium tabular-nums transition ${
                  riskPct === preset
                    ? "border-emerald-400 bg-emerald-500/20 text-emerald-300"
                    : "border-slate-700 bg-slate-900 text-slate-400 hover:text-slate-200"
                }`}
              >
                {preset}%
              </button>
            ))}
          </div>
        </div>

        {/* Target Horizon Toggle */}
        <div className="flex items-center justify-between rounded-lg border border-slate-800 bg-slate-950/60 p-1.5">
          <span className="pl-1 text-[11px] text-slate-400">Target Preset</span>
          <div className="flex gap-1">
            {(["7d", "15d"] as const).map((hz) => (
              <button
                key={hz}
                type="button"
                onClick={() => setTargetHorizon(hz)}
                className={`rounded px-2.5 py-1 text-[11px] font-semibold uppercase transition ${
                  targetHorizon === hz
                    ? "bg-cyan-500 text-slate-950"
                    : "text-slate-400 hover:text-slate-200"
                }`}
              >
                {hz} ({hz === "7d" ? "+12%" : "+25%"})
              </button>
            ))}
          </div>
        </div>

        {/* Entry / Stop / TP Inputs */}
        <div className="grid grid-cols-3 gap-2">
          <div>
            <label className="mb-1 block text-[10px] uppercase text-slate-400">Entry</label>
            <input
              type="number"
              step="any"
              value={entryPrice}
              onChange={(e) => setEntryPrice(Number(e.target.value) || 0)}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2 py-1.5 text-slate-100 tabular-nums focus:border-cyan-400 focus:outline-none"
            />
          </div>
          <div>
            <label className="mb-1 block text-[10px] uppercase text-rose-400">
              Stop-Loss
            </label>
            <input
              type="number"
              step="any"
              value={stopLoss}
              onChange={(e) => setStopLoss(Number(e.target.value) || 0)}
              className="w-full rounded-lg border border-rose-500/40 bg-slate-950 px-2 py-1.5 text-rose-300 tabular-nums focus:border-rose-400 focus:outline-none"
            />
          </div>
          <div>
            <label className="mb-1 block text-[10px] uppercase text-emerald-400">
              Take-Profit
            </label>
            <input
              type="number"
              step="any"
              value={takeProfit}
              onChange={(e) => setTakeProfit(Number(e.target.value) || 0)}
              className="w-full rounded-lg border border-emerald-500/40 bg-slate-950 px-2 py-1.5 text-emerald-300 tabular-nums focus:border-emerald-400 focus:outline-none"
            />
          </div>
        </div>

        {/* Computed Sizing Output */}
        <div className="grid grid-cols-2 gap-2 rounded-lg border border-slate-800 bg-slate-950/80 p-3 tabular-nums">
          <div>
            <div className="text-[10px] uppercase text-slate-400">Position Size</div>
            <div className="mt-0.5 text-sm font-bold text-slate-50">
              {result.position_size_units.toLocaleString()} {candidate.base_asset}
            </div>
            <div className="text-[11px] text-slate-400">
              Notional ${result.position_notional_usd.toLocaleString()}
            </div>
          </div>
          <div>
            <div className="text-[10px] uppercase text-slate-400">Required Margin</div>
            <div className="mt-0.5 text-sm font-bold text-cyan-300">
              ${result.required_margin_usd.toLocaleString()}
            </div>
            <div className="text-[11px] text-slate-400">
              Stop Dist: -{result.stop_distance_pct}%
            </div>
          </div>
          <div className="border-t border-slate-800 pt-2">
            <div className="text-[10px] uppercase text-slate-400">Reward : Risk</div>
            <div
              className={`mt-0.5 text-sm font-bold ${
                result.reward_risk_ratio >= 2.0 ? "text-emerald-400" : "text-amber-300"
              }`}
            >
              {result.reward_risk_ratio.toFixed(2)}R
            </div>
          </div>
          <div className="border-t border-slate-800 pt-2">
            <div className="text-[10px] uppercase text-slate-400">Projected Profit</div>
            <div className="mt-0.5 text-sm font-bold text-emerald-400">
              +${result.projected_profit_usd.toLocaleString()}
            </div>
          </div>
        </div>

        {result.liquidation_warning && (
          <div className="flex items-center gap-2 rounded-lg border border-rose-500/40 bg-rose-500/10 px-3 py-2 text-[11px] text-rose-300">
            <AlertTriangle className="h-4 w-4 shrink-0" />
            <span>
              Warning: Stop distance ({result.stop_distance_pct}%) approaches isolated
              liquidation threshold at {leverage}x leverage. Reduce leverage.
            </span>
          </div>
        )}
      </div>
    </div>
  );
}
