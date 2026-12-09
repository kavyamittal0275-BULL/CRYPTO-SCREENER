"use client";

import { ArrowUpRight, Flame, ShieldAlert, Target } from "lucide-react";
import { BreakoutCandidate } from "@/types/quant";

interface WatchlistGridProps {
  candidates: BreakoutCandidate[];
  selectedSymbol: string;
  onSelect: (candidate: BreakoutCandidate) => void;
}

function formatPx(px: number): string {
  if (px >= 100) return px.toLocaleString(undefined, { maximumFractionDigits: 2 });
  if (px >= 1) return px.toFixed(3);
  return px.toFixed(4);
}

export function WatchlistGrid({
  candidates,
  selectedSymbol,
  onSelect,
}: WatchlistGridProps) {
  const top10 = candidates.slice(0, 10);

  return (
    <section className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Flame className="h-4 w-4 text-amber-400" />
          <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-200">
            Top 10 High-Probability Breakout Watchlist (7D &amp; 15D)
          </h2>
        </div>
        <span className="text-xs text-slate-400">
          Composite Confluence = 50% ML Prob · 30% Squeeze/Tech · 20% Derivatives/Vol
        </span>
      </div>

      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-5">
        {top10.map((item) => {
          const isSelected = item.symbol === selectedSymbol;
          const p7 = Math.round(item.forecast_7d.upside_probability * 100);
          const p15 = Math.round(item.forecast_15d.upside_probability * 100);

          return (
            <button
              key={`${item.exchange}-${item.symbol}`}
              type="button"
              onClick={() => onSelect(item)}
              className={`group flex flex-col justify-between rounded-xl border p-3.5 text-left transition ${
                isSelected
                  ? "border-cyan-400/80 bg-[#0d1829] shadow-[0_0_24px_rgba(34,211,238,0.12)]"
                  : "border-slate-800/90 bg-[#0b111d] hover:border-slate-700 hover:bg-[#0e1626]"
              }`}
            >
              <div>
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <div className="flex items-center gap-1.5">
                      <span className="rounded bg-slate-800 px-1.5 py-0.5 text-[10px] font-bold text-slate-300 tabular-nums">
                        #{item.rank}
                      </span>
                      <span className="text-sm font-bold text-slate-50">
                        {item.base_asset}
                      </span>
                      <span className="text-[10px] uppercase text-slate-400">
                        {item.exchange}
                      </span>
                    </div>
                    <div className="mt-1 flex items-baseline gap-2 tabular-nums">
                      <span className="text-sm font-semibold text-slate-200">
                        ${formatPx(item.price)}
                      </span>
                      <span
                        className={`text-[11px] font-medium ${
                          item.change_24h_pct >= 0 ? "text-emerald-400" : "text-rose-400"
                        }`}
                      >
                        {item.change_24h_pct >= 0 ? "+" : ""}
                        {item.change_24h_pct.toFixed(2)}%
                      </span>
                    </div>
                  </div>

                  <div className="text-right">
                    <div className="text-[10px] uppercase tracking-wider text-slate-400">
                      Score
                    </div>
                    <div
                      className={`text-lg font-bold leading-tight tabular-nums ${
                        item.confluence_score >= 80
                          ? "text-emerald-400"
                          : item.confluence_score >= 70
                          ? "text-cyan-400"
                          : "text-amber-300"
                      }`}
                    >
                      {item.confluence_score.toFixed(1)}
                    </div>
                  </div>
                </div>

                {/* Dual Horizon Probability Bars */}
                <div className="mt-3 grid grid-cols-2 gap-2 rounded-lg border border-slate-800/80 bg-slate-950/60 p-2 text-[11px] tabular-nums">
                  <div>
                    <div className="flex items-center justify-between text-slate-400">
                      <span>7D (+12%)</span>
                      <span className="font-semibold text-emerald-400">{p7}%</span>
                    </div>
                    <div className="mt-1 h-1.5 w-full overflow-hidden rounded-full bg-slate-800">
                      <div
                        className="h-full rounded-full bg-emerald-400"
                        style={{ width: `${p7}%` }}
                      />
                    </div>
                  </div>
                  <div>
                    <div className="flex items-center justify-between text-slate-400">
                      <span>15D (+25%)</span>
                      <span className="font-semibold text-cyan-400">{p15}%</span>
                    </div>
                    <div className="mt-1 h-1.5 w-full overflow-hidden rounded-full bg-slate-800">
                      <div
                        className="h-full rounded-full bg-cyan-400"
                        style={{ width: `${p15}%` }}
                      />
                    </div>
                  </div>
                </div>

                {/* Key Catalysts */}
                <div className="mt-2.5 flex flex-wrap gap-1">
                  {item.catalysts.slice(0, 2).map((cat) => (
                    <span
                      key={cat}
                      className="inline-block max-w-full truncate rounded border border-slate-800 bg-slate-900/90 px-1.5 py-0.5 text-[10px] text-slate-300"
                    >
                      {cat}
                    </span>
                  ))}
                </div>
              </div>

              {/* Risk / Target Footer */}
              <div className="mt-3 flex items-center justify-between border-t border-slate-800/70 pt-2 text-[10px] tabular-nums">
                <span className="inline-flex items-center gap-1 text-rose-400">
                  <ShieldAlert className="h-3 w-3" />
                  SL ${formatPx(item.levels.stop_loss)}
                </span>
                <span className="inline-flex items-center gap-1 text-emerald-400">
                  <Target className="h-3 w-3" />
                  TP15 ${formatPx(item.levels.take_profit_15d)}
                  <ArrowUpRight className="h-3 w-3 opacity-70 group-hover:translate-x-0.5" />
                </span>
              </div>
            </button>
          );
        })}
      </div>
    </section>
  );
}
