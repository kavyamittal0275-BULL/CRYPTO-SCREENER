"use client";

import { useMemo, useState } from "react";
import { ArrowUpDown, BarChart3 } from "lucide-react";
import { BreakoutCandidate } from "@/types/quant";

interface LeaderboardTableProps {
  candidates: BreakoutCandidate[];
  selectedSymbol: string;
  onSelect: (candidate: BreakoutCandidate) => void;
}

type SortKey =
  | "confluence_score"
  | "prob_7d"
  | "prob_15d"
  | "bbw"
  | "rvol"
  | "oi_24h"
  | "alpha_btc";

function formatUsdCompact(n: number): string {
  if (n >= 1e9) return `$${(n / 1e9).toFixed(2)}B`;
  if (n >= 1e6) return `$${(n / 1e6).toFixed(0)}M`;
  return `$${n.toLocaleString()}`;
}

export function LeaderboardTable({
  candidates,
  selectedSymbol,
  onSelect,
}: LeaderboardTableProps) {
  const [sortKey, setSortKey] = useState<SortKey>("confluence_score");
  const [sortAsc, setSortAsc] = useState(false);

  const sorted = useMemo(() => {
    const getVal = (c: BreakoutCandidate): number => {
      const sig1d = c.timeframe_signals["1d"];
      switch (sortKey) {
        case "prob_7d":
          return c.forecast_7d.upside_probability;
        case "prob_15d":
          return c.forecast_15d.upside_probability;
        case "bbw":
          return sig1d?.bbw_percentile_90d ?? 50;
        case "rvol":
          return sig1d?.rvol_20d ?? 1;
        case "oi_24h":
          return c.derivatives.oi_change_24h_pct;
        case "alpha_btc":
          return sig1d?.alpha_btc_7d ?? 0;
        default:
          return c.confluence_score;
      }
    };

    return [...candidates].sort((a, b) =>
      sortAsc ? getVal(a) - getVal(b) : getVal(b) - getVal(a)
    );
  }, [candidates, sortKey, sortAsc]);

  function handleSort(key: SortKey) {
    if (sortKey === key) {
      setSortAsc((prev) => !prev);
    } else {
      setSortKey(key);
      setSortAsc(key === "bbw"); // lower BBW percentile is tighter squeeze
    }
  }

  return (
    <section className="rounded-xl border border-slate-800/90 bg-[#0b111d] p-4">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <BarChart3 className="h-4 w-4 text-cyan-400" />
          <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-100">
            Real-Time Screener Leaderboard (Top {candidates.length} Liquid Pairs)
          </h2>
        </div>
        <span className="text-xs text-slate-400">
          Click any row to inspect TradingView chart, P10/P50/P90 cone &amp; Risk Sizing
        </span>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full border-collapse text-left text-xs tabular-nums">
          <thead>
            <tr className="border-b border-slate-800 text-[11px] uppercase tracking-wider text-slate-400">
              <th className="py-2.5 pr-3">Rank / Pair</th>
              <th className="py-2.5 px-3">Price</th>
              <th className="py-2.5 px-3">24h Vol</th>
              <th className="py-2.5 px-3">
                <button
                  type="button"
                  onClick={() => handleSort("confluence_score")}
                  className="inline-flex items-center gap-1 hover:text-slate-200"
                >
                  Confluence <ArrowUpDown className="h-3 w-3" />
                </button>
              </th>
              <th className="py-2.5 px-3">
                <button
                  type="button"
                  onClick={() => handleSort("prob_7d")}
                  className="inline-flex items-center gap-1 hover:text-slate-200"
                >
                  7D Prob <ArrowUpDown className="h-3 w-3" />
                </button>
              </th>
              <th className="py-2.5 px-3">
                <button
                  type="button"
                  onClick={() => handleSort("prob_15d")}
                  className="inline-flex items-center gap-1 hover:text-slate-200"
                >
                  15D Prob <ArrowUpDown className="h-3 w-3" />
                </button>
              </th>
              <th className="py-2.5 px-3">
                <button
                  type="button"
                  onClick={() => handleSort("bbw")}
                  className="inline-flex items-center gap-1 hover:text-slate-200"
                >
                  BBW Pct <ArrowUpDown className="h-3 w-3" />
                </button>
              </th>
              <th className="py-2.5 px-3">
                <button
                  type="button"
                  onClick={() => handleSort("rvol")}
                  className="inline-flex items-center gap-1 hover:text-slate-200"
                >
                  RVOL <ArrowUpDown className="h-3 w-3" />
                </button>
              </th>
              <th className="py-2.5 px-3">
                <button
                  type="button"
                  onClick={() => handleSort("oi_24h")}
                  className="inline-flex items-center gap-1 hover:text-slate-200"
                >
                  OI 24h Δ <ArrowUpDown className="h-3 w-3" />
                </button>
              </th>
              <th className="py-2.5 px-3">Funding</th>
              <th className="py-2.5 px-3">
                <button
                  type="button"
                  onClick={() => handleSort("alpha_btc")}
                  className="inline-flex items-center gap-1 hover:text-slate-200"
                >
                  BTC 7D α <ArrowUpDown className="h-3 w-3" />
                </button>
              </th>
              <th className="py-2.5 pl-3 text-right">R:R (15D)</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/60">
            {sorted.map((c) => {
              const sig1d = c.timeframe_signals["1d"];
              const isSelected = c.symbol === selectedSymbol;

              return (
                <tr
                  key={`${c.exchange}-${c.symbol}`}
                  onClick={() => onSelect(c)}
                  className={`cursor-pointer transition ${
                    isSelected
                      ? "bg-cyan-500/10"
                      : "hover:bg-slate-900/70"
                  }`}
                >
                  <td className="py-2.5 pr-3">
                    <div className="flex items-center gap-2">
                      <span className="w-5 text-slate-500">#{c.rank}</span>
                      <span className="font-semibold text-slate-100">{c.symbol}</span>
                      <span className="rounded bg-slate-800 px-1.5 py-0.5 text-[10px] uppercase text-slate-400">
                        {c.exchange}
                      </span>
                    </div>
                  </td>
                  <td className="py-2.5 px-3 font-medium text-slate-200">
                    ${c.price.toLocaleString(undefined, { maximumFractionDigits: 4 })}
                  </td>
                  <td className="py-2.5 px-3 text-slate-300">
                    {formatUsdCompact(c.volume_24h_usd)}
                  </td>
                  <td className="py-2.5 px-3">
                    <span
                      className={`font-bold ${
                        c.confluence_score >= 80
                          ? "text-emerald-400"
                          : c.confluence_score >= 70
                          ? "text-cyan-400"
                          : "text-amber-300"
                      }`}
                    >
                      {c.confluence_score.toFixed(1)}
                    </span>
                  </td>
                  <td className="py-2.5 px-3 font-semibold text-emerald-400">
                    {Math.round(c.forecast_7d.upside_probability * 100)}%
                  </td>
                  <td className="py-2.5 px-3 font-semibold text-cyan-400">
                    {Math.round(c.forecast_15d.upside_probability * 100)}%
                  </td>
                  <td className="py-2.5 px-3">
                    <span
                      className={
                        (sig1d?.bbw_percentile_90d ?? 50) < 15
                          ? "font-semibold text-cyan-300"
                          : "text-slate-300"
                      }
                    >
                      {(sig1d?.bbw_percentile_90d ?? 50).toFixed(1)}%
                    </span>
                  </td>
                  <td className="py-2.5 px-3 text-slate-200">
                    {(sig1d?.rvol_20d ?? 1).toFixed(2)}x
                  </td>
                  <td className="py-2.5 px-3 text-amber-300">
                    +{c.derivatives.oi_change_24h_pct.toFixed(1)}%
                  </td>
                  <td
                    className={`py-2.5 px-3 ${
                      c.derivatives.funding_rate_pct <= 0
                        ? "text-emerald-400"
                        : "text-slate-300"
                    }`}
                  >
                    {c.derivatives.funding_rate_pct >= 0 ? "+" : ""}
                    {c.derivatives.funding_rate_pct.toFixed(4)}%
                  </td>
                  <td className="py-2.5 px-3 text-emerald-400">
                    +{(sig1d?.alpha_btc_7d ?? 0).toFixed(1)}%
                  </td>
                  <td className="py-2.5 pl-3 text-right font-semibold text-slate-100">
                    {c.levels.risk_reward_15d.toFixed(2)}R
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </section>
  );
}
