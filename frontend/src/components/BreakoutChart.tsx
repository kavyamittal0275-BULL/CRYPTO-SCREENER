"use client";

import { useEffect, useRef, useState } from "react";
import {
  CandlestickSeriesPartialOptions,
  ColorType,
  createChart,
  IChartApi,
  LineStyle,
  Time,
} from "lightweight-charts";
import { Layers, TrendingUp } from "lucide-react";
import { BreakoutCandidate, ChartSeriesResponse, Timeframe } from "@/types/quant";

interface BreakoutChartProps {
  candidate: BreakoutCandidate;
  chartData: ChartSeriesResponse;
  timeframe: Timeframe;
  onTimeframeChange: (tf: Timeframe) => void;
}

function formatPx(px: number): string {
  if (px >= 100) return px.toLocaleString(undefined, { maximumFractionDigits: 2 });
  if (px >= 1) return px.toFixed(3);
  return px.toFixed(4);
}

export function BreakoutChart({
  candidate,
  chartData,
  timeframe,
  onTimeframeChange,
}: BreakoutChartProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const [showEmas, setShowEmas] = useState(true);
  const [showLevels, setShowLevels] = useState(true);
  const [showCones, setShowCones] = useState(true);

  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    const chart = createChart(container, {
      layout: {
        background: { type: ColorType.Solid, color: "#090f1a" },
        textColor: "#94a3b8",
        fontSize: 11,
      },
      grid: {
        vertLines: { color: "rgba(30, 41, 59, 0.45)" },
        horzLines: { color: "rgba(30, 41, 59, 0.45)" },
      },
      crosshair: {
        vertLine: { color: "rgba(56, 189, 248, 0.5)", width: 1, style: LineStyle.Dashed },
        horzLine: { color: "rgba(56, 189, 248, 0.5)", width: 1, style: LineStyle.Dashed },
      },
      rightPriceScale: {
        borderColor: "#1e293b",
        scaleMargins: { top: 0.12, bottom: 0.18 },
      },
      timeScale: {
        borderColor: "#1e293b",
        timeVisible: true,
        rightOffset: 18,
      },
      width: container.clientWidth,
      height: 430,
    });
    chartRef.current = chart;

    const candleOpts: CandlestickSeriesPartialOptions = {
      upColor: "#10b981",
      downColor: "#f43f5e",
      borderUpColor: "#10b981",
      borderDownColor: "#f43f5e",
      wickUpColor: "#10b981",
      wickDownColor: "#f43f5e",
    };
    const candleSeries = chart.addCandlestickSeries(candleOpts);
    candleSeries.setData(
      chartData.candles.map((c) => ({
        time: c.time as Time,
        open: c.open,
        high: c.high,
        low: c.low,
        close: c.close,
      }))
    );

    // Volume histogram at bottom
    const volSeries = chart.addHistogramSeries({
      priceFormat: { type: "volume" },
      priceScaleId: "",
    });
    volSeries.priceScale().applyOptions({
      scaleMargins: { top: 0.84, bottom: 0 },
    });
    volSeries.setData(
      chartData.candles.map((c) => ({
        time: c.time as Time,
        value: c.volume,
        color: c.close >= c.open ? "rgba(16, 185, 129, 0.25)" : "rgba(244, 63, 94, 0.25)",
      }))
    );

    // EMA 20 / 50 / 200 Ribbon
    if (showEmas) {
      const ema20 = chart.addLineSeries({
        color: "#38bdf8",
        lineWidth: 1,
        priceLineVisible: false,
        lastValueVisible: false,
        title: "EMA20",
      });
      ema20.setData(
        chartData.candles
          .filter((c) => c.ema_20 != null)
          .map((c) => ({ time: c.time as Time, value: c.ema_20 as number }))
      );

      const ema50 = chart.addLineSeries({
        color: "#f59e0b",
        lineWidth: 1,
        priceLineVisible: false,
        lastValueVisible: false,
        title: "EMA50",
      });
      ema50.setData(
        chartData.candles
          .filter((c) => c.ema_50 != null)
          .map((c) => ({ time: c.time as Time, value: c.ema_50 as number }))
      );

      const ema200 = chart.addLineSeries({
        color: "#a855f7",
        lineWidth: 2,
        priceLineVisible: false,
        lastValueVisible: false,
        title: "EMA200",
      });
      ema200.setData(
        chartData.candles
          .filter((c) => c.ema_200 != null)
          .map((c) => ({ time: c.time as Time, value: c.ema_200 as number }))
      );
    }

    // Support/Resistance + Entry/SL/TP Price Lines
    if (showLevels) {
      const { levels } = chartData;
      candleSeries.createPriceLine({
        price: levels.stop_loss,
        color: "#f43f5e",
        lineWidth: 2,
        lineStyle: LineStyle.Dashed,
        axisLabelVisible: true,
        title: "SL Invalidation",
      });
      candleSeries.createPriceLine({
        price: levels.take_profit_7d,
        color: "#10b981",
        lineWidth: 1,
        lineStyle: LineStyle.Dashed,
        axisLabelVisible: true,
        title: "TP 7D (+12%)",
      });
      candleSeries.createPriceLine({
        price: levels.take_profit_15d,
        color: "#22d3ee",
        lineWidth: 2,
        lineStyle: LineStyle.Dashed,
        axisLabelVisible: true,
        title: "TP 15D (+25%)",
      });
      levels.support_zones.forEach((sup, idx) => {
        candleSeries.createPriceLine({
          price: sup,
          color: "rgba(52, 211, 153, 0.45)",
          lineWidth: 1,
          lineStyle: LineStyle.Dotted,
          axisLabelVisible: false,
          title: `Support ${idx + 1}`,
        });
      });
      levels.resistance_zones.forEach((res, idx) => {
        candleSeries.createPriceLine({
          price: res,
          color: "rgba(251, 146, 60, 0.45)",
          lineWidth: 1,
          lineStyle: LineStyle.Dotted,
          axisLabelVisible: false,
          title: `Resistance ${idx + 1}`,
        });
      });
    }

    // 7D / 15D Projected P10 / P50 / P90 Confidence Cones
    if (showCones && chartData.candles.length > 0 && chartData.trajectory_cone.length > 0) {
      const lastCandle = chartData.candles[chartData.candles.length - 1];
      const anchor = { time: lastCandle.time as Time, value: lastCandle.close };

      const p90Series = chart.addLineSeries({
        color: "rgba(34, 211, 238, 0.85)",
        lineWidth: 2,
        lineStyle: LineStyle.Dashed,
        title: "P90 Upper",
      });
      p90Series.setData([
        anchor,
        ...chartData.trajectory_cone.map((pt) => ({ time: pt.time as Time, value: pt.p90 })),
      ]);

      const p50Series = chart.addLineSeries({
        color: "#10b981",
        lineWidth: 2,
        title: "P50 Median",
      });
      p50Series.setData([
        anchor,
        ...chartData.trajectory_cone.map((pt) => ({ time: pt.time as Time, value: pt.p50 })),
      ]);

      const p10Series = chart.addLineSeries({
        color: "rgba(244, 63, 94, 0.75)",
        lineWidth: 1,
        lineStyle: LineStyle.Dashed,
        title: "P10 Lower",
      });
      p10Series.setData([
        anchor,
        ...chartData.trajectory_cone.map((pt) => ({ time: pt.time as Time, value: pt.p10 })),
      ]);
    }

    chart.timeScale().fitContent();

    const observer = new ResizeObserver((entries) => {
      for (const entry of entries) {
        chart.applyOptions({ width: entry.contentRect.width });
      }
    });
    observer.observe(container);

    return () => {
      observer.disconnect();
      chart.remove();
    };
  }, [chartData, showEmas, showLevels, showCones]);

  const tfSig = candidate.timeframe_signals[timeframe] ?? candidate.timeframe_signals["1d"];

  return (
    <div className="rounded-xl border border-slate-800/90 bg-[#0b111d] p-4">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <TrendingUp className="h-4 w-4 text-cyan-400" />
            <h3 className="text-base font-bold text-slate-50">{candidate.symbol}</h3>
            <span className="rounded bg-slate-800 px-2 py-0.5 text-[11px] uppercase text-slate-300">
              {candidate.exchange} · {candidate.market_type}
            </span>
            <span className="rounded border border-emerald-500/30 bg-emerald-500/10 px-2 py-0.5 text-[11px] font-semibold text-emerald-300 tabular-nums">
              Confluence {candidate.confluence_score.toFixed(1)}/100
            </span>
          </div>
          <div className="mt-1 flex flex-wrap items-center gap-3 text-xs text-slate-400 tabular-nums">
            <span>
              Entry Zone:{" "}
              <strong className="text-slate-200">
                ${formatPx(candidate.levels.entry_zone_low)} – $
                {formatPx(candidate.levels.entry_zone_high)}
              </strong>
            </span>
            <span>
              Stop:{" "}
              <strong className="text-rose-400">
                ${formatPx(candidate.levels.stop_loss)}
              </strong>
            </span>
            <span>
              7D P50:{" "}
              <strong className="text-emerald-400">
                ${formatPx(candidate.forecast_7d.p50_price)} (
                {candidate.forecast_7d.expected_return_p50_pct >= 0 ? "+" : ""}
                {candidate.forecast_7d.expected_return_p50_pct}%)
              </strong>
            </span>
            <span>
              15D P90:{" "}
              <strong className="text-cyan-400">
                ${formatPx(candidate.forecast_15d.p90_price)}
              </strong>
            </span>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {/* Timeframe Selector */}
          <div className="flex rounded-lg border border-slate-800 bg-slate-950 p-0.5 text-xs">
            {(["4h", "1d", "3d"] as Timeframe[]).map((tf) => (
              <button
                key={tf}
                type="button"
                onClick={() => onTimeframeChange(tf)}
                className={`rounded-md px-2.5 py-1 font-semibold uppercase transition ${
                  timeframe === tf
                    ? "bg-cyan-500 text-slate-950"
                    : "text-slate-400 hover:text-slate-200"
                }`}
              >
                {tf}
              </button>
            ))}
          </div>

          {/* Overlay Toggles */}
          <button
            type="button"
            onClick={() => setShowEmas((v) => !v)}
            className={`inline-flex items-center gap-1 rounded-lg border px-2.5 py-1 text-xs font-medium transition ${
              showEmas
                ? "border-sky-500/40 bg-sky-500/10 text-sky-300"
                : "border-slate-800 bg-slate-900 text-slate-400"
            }`}
          >
            <Layers className="h-3 w-3" /> EMA Ribbon
          </button>
          <button
            type="button"
            onClick={() => setShowLevels((v) => !v)}
            className={`rounded-lg border px-2.5 py-1 text-xs font-medium transition ${
              showLevels
                ? "border-amber-500/40 bg-amber-500/10 text-amber-300"
                : "border-slate-800 bg-slate-900 text-slate-400"
            }`}
          >
            S/R &amp; SL/TP
          </button>
          <button
            type="button"
            onClick={() => setShowCones((v) => !v)}
            className={`rounded-lg border px-2.5 py-1 text-xs font-medium transition ${
              showCones
                ? "border-emerald-500/40 bg-emerald-500/10 text-emerald-300"
                : "border-slate-800 bg-slate-900 text-slate-400"
            }`}
          >
            7D/15D Cones
          </button>
        </div>
      </div>

      <div
        ref={containerRef}
        className="w-full overflow-hidden rounded-lg border border-slate-800/80"
      />

      {/* Multi-Factor Telemetry Strip */}
      {tfSig && (
        <div className="mt-3 grid grid-cols-2 gap-2 text-xs sm:grid-cols-3 lg:grid-cols-6 tabular-nums">
          <div className="rounded-lg border border-slate-800/80 bg-slate-950/70 p-2">
            <div className="text-[10px] uppercase text-slate-400">BBW 90D Pct</div>
            <div className="mt-0.5 font-semibold text-cyan-300">
              {tfSig.bbw_percentile_90d.toFixed(1)}%{" "}
              {tfSig.kc_squeeze_on ? "· KC ON" : ""}
            </div>
          </div>
          <div className="rounded-lg border border-slate-800/80 bg-slate-950/70 p-2">
            <div className="text-[10px] uppercase text-slate-400">RVOL / CMF(20)</div>
            <div className="mt-0.5 font-semibold text-emerald-300">
              {tfSig.rvol_20d.toFixed(2)}x · {tfSig.cmf_20.toFixed(2)}
            </div>
          </div>
          <div className="rounded-lg border border-slate-800/80 bg-slate-950/70 p-2">
            <div className="text-[10px] uppercase text-slate-400">RSI(14) / ADX(14)</div>
            <div className="mt-0.5 font-semibold text-slate-100">
              {tfSig.rsi_14.toFixed(1)} · {tfSig.adx_14.toFixed(1)}
            </div>
          </div>
          <div className="rounded-lg border border-slate-800/80 bg-slate-950/70 p-2">
            <div className="text-[10px] uppercase text-slate-400">7D Alpha vs BTC</div>
            <div className="mt-0.5 font-semibold text-emerald-400">
              {tfSig.alpha_btc_7d >= 0 ? "+" : ""}
              {tfSig.alpha_btc_7d.toFixed(1)}%
            </div>
          </div>
          <div className="rounded-lg border border-slate-800/80 bg-slate-950/70 p-2">
            <div className="text-[10px] uppercase text-slate-400">OI 24h / 7D Δ</div>
            <div className="mt-0.5 font-semibold text-amber-300">
              +{candidate.derivatives.oi_change_24h_pct.toFixed(1)}% / +
              {candidate.derivatives.oi_change_7d_pct.toFixed(1)}%
            </div>
          </div>
          <div className="rounded-lg border border-slate-800/80 bg-slate-950/70 p-2">
            <div className="text-[10px] uppercase text-slate-400">Funding (8h)</div>
            <div
              className={`mt-0.5 font-semibold ${
                candidate.derivatives.funding_rate_pct <= 0
                  ? "text-emerald-400"
                  : "text-slate-200"
              }`}
            >
              {candidate.derivatives.funding_rate_pct >= 0 ? "+" : ""}
              {candidate.derivatives.funding_rate_pct.toFixed(4)}%
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
