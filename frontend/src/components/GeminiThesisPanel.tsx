"use client";

import { useState } from "react";
import { BrainCircuit, CheckCircle2, RefreshCw, ShieldAlert } from "lucide-react";
import { requestGeminiThesis } from "@/lib/api";
import { BreakoutCandidate, GeminiTradeThesis } from "@/types/quant";

interface GeminiThesisPanelProps {
  candidate: BreakoutCandidate;
  marketRegime: string;
}

export function GeminiThesisPanel({
  candidate,
  marketRegime,
}: GeminiThesisPanelProps) {
  const [customThesis, setCustomThesis] = useState<Record<string, GeminiTradeThesis>>({});
  const [loading, setLoading] = useState(false);

  const thesis = customThesis[candidate.symbol] ?? candidate.thesis;

  async function handleRefresh() {
    setLoading(true);
    try {
      const updated = await requestGeminiThesis(candidate, marketRegime);
      setCustomThesis((prev) => ({ ...prev, [candidate.symbol]: updated }));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="rounded-xl border border-slate-800/90 bg-[#0b111d] p-4">
      <div className="mb-3 flex items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <BrainCircuit className="h-4 w-4 text-indigo-400" />
          <h3 className="text-sm font-semibold uppercase tracking-wider text-slate-100">
            Gemini AI Reasoning Thesis
          </h3>
        </div>
        <button
          type="button"
          onClick={handleRefresh}
          disabled={loading}
          className="inline-flex items-center gap-1 rounded-lg border border-indigo-500/30 bg-indigo-500/10 px-2.5 py-1 text-[11px] font-medium text-indigo-300 transition hover:bg-indigo-500/20 disabled:opacity-60"
        >
          <RefreshCw className={`h-3 w-3 ${loading ? "animate-spin" : ""}`} />
          Synthesize
        </button>
      </div>

      {thesis ? (
        <div className="space-y-3 text-xs">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="rounded border border-indigo-500/30 bg-indigo-500/15 px-2 py-0.5 font-semibold text-indigo-200">
              {thesis.conviction_tier}
            </span>
            <span className="text-[11px] text-slate-400 tabular-nums">
              Sentiment Alignment:{" "}
              <strong className="text-emerald-400">
                {thesis.sentiment_alignment_score}/100
              </strong>
            </span>
          </div>

          <p className="leading-relaxed text-slate-200">{thesis.executive_summary}</p>

          <div className="space-y-1.5 rounded-lg border border-slate-800/80 bg-slate-950/60 p-2.5">
            <div className="text-[10px] font-semibold uppercase tracking-wider text-emerald-400">
              Bull Catalysts
            </div>
            {thesis.bull_case_catalysts.map((item) => (
              <div key={item} className="flex items-start gap-1.5 text-slate-300">
                <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-400" />
                <span>{item}</span>
              </div>
            ))}
          </div>

          <div className="space-y-1.5 rounded-lg border border-slate-800/80 bg-slate-950/60 p-2.5">
            <div className="text-[10px] font-semibold uppercase tracking-wider text-rose-400">
              Invalidation Risks
            </div>
            {thesis.invalidation_risks.map((risk) => (
              <div key={risk} className="flex items-start gap-1.5 text-slate-300">
                <ShieldAlert className="mt-0.5 h-3.5 w-3.5 shrink-0 text-rose-400" />
                <span>{risk}</span>
              </div>
            ))}
          </div>

          <div className="rounded-lg border border-cyan-500/20 bg-cyan-500/5 p-2.5">
            <div className="mb-1 text-[10px] font-semibold uppercase tracking-wider text-cyan-300">
              Execution Plan
            </div>
            <p className="leading-relaxed text-slate-200">{thesis.execution_plan}</p>
          </div>
        </div>
      ) : (
        <p className="text-xs text-slate-400">
          Click Synthesize to generate a structured Gemini trade thesis for{" "}
          {candidate.symbol}.
        </p>
      )}
    </div>
  );
}
