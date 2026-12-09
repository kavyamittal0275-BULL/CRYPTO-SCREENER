"use client";

import { Activity, Cpu, RefreshCw, ShieldCheck, Wifi, WifiOff } from "lucide-react";

interface HeaderBarProps {
  regime: string;
  btcPrice: number;
  ethPrice: number;
  universeScanned: number;
  liquidPairs: number;
  scannedAt: string;
  isLiveBackend: boolean;
  isScanning: boolean;
  onTriggerScan: () => void;
}

export function HeaderBar({
  regime,
  btcPrice,
  ethPrice,
  universeScanned,
  liquidPairs,
  scannedAt,
  isLiveBackend,
  isScanning,
  onTriggerScan,
}: HeaderBarProps) {
  const formattedTime = new Date(scannedAt).toLocaleTimeString([], {
    hour: "2-digit",
    minute: "2-digit",
  });

  return (
    <header className="sticky top-0 z-30 border-b border-slate-800/80 bg-[#060911]/95 backdrop-blur-md">
      <div className="mx-auto flex max-w-[1600px] flex-wrap items-center justify-between gap-4 px-4 py-3 sm:px-6">
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg border border-cyan-500/30 bg-cyan-500/10 text-cyan-400">
            <Activity className="h-5 w-5" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-base font-semibold tracking-tight text-slate-50 sm:text-lg">
                CryptoQuant <span className="text-cyan-400">Breakout Terminal</span>
              </h1>
              <span className="rounded border border-emerald-500/30 bg-emerald-500/10 px-2 py-0.5 text-[11px] font-medium text-emerald-300">
                7D / 15D Engine
              </span>
            </div>
            <p className="text-xs text-slate-400">
              Multi-Exchange (Binance · Bybit · Coinbase · Kraken) · 4H / 1D / 3D Confluence
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-3 text-xs">
          <div className="flex items-center gap-3 rounded-lg border border-slate-800 bg-slate-900/70 px-3 py-1.5 tabular-nums">
            <span className="text-slate-400">
              BTC{" "}
              <strong className="font-semibold text-slate-100">
                ${btcPrice.toLocaleString()}
              </strong>
            </span>
            <span className="h-3 w-px bg-slate-700" />
            <span className="text-slate-400">
              ETH{" "}
              <strong className="font-semibold text-slate-100">
                ${ethPrice.toLocaleString()}
              </strong>
            </span>
          </div>

          <div className="hidden items-center gap-2 rounded-lg border border-indigo-500/30 bg-indigo-500/10 px-3 py-1.5 md:flex">
            <Cpu className="h-3.5 w-3.5 text-indigo-400" />
            <span className="text-slate-300">Regime:</span>
            <span className="font-semibold text-indigo-300">{regime}</span>
          </div>

          <div className="hidden items-center gap-2 rounded-lg border border-slate-800 bg-slate-900/70 px-3 py-1.5 tabular-nums lg:flex">
            <ShieldCheck className="h-3.5 w-3.5 text-emerald-400" />
            <span className="text-slate-400">Universe:</span>
            <span className="font-semibold text-slate-100">
              {liquidPairs} / {universeScanned}
            </span>
            <span className="text-slate-500">(&gt;$2M vol)</span>
          </div>

          <div
            className={`flex items-center gap-1.5 rounded-lg border px-2.5 py-1.5 ${
              isLiveBackend
                ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-300"
                : "border-amber-500/30 bg-amber-500/10 text-amber-300"
            }`}
            title={
              isLiveBackend
                ? "Connected to FastAPI + TimescaleDB backend"
                : "FastAPI offline — showing calibrated quantitative simulation"
            }
          >
            {isLiveBackend ? <Wifi className="h-3.5 w-3.5" /> : <WifiOff className="h-3.5 w-3.5" />}
            <span className="font-medium">
              {isLiveBackend ? "Live API" : "Simulated Feed"}
            </span>
            <span className="text-[10px] opacity-75">· {formattedTime}</span>
          </div>

          <button
            type="button"
            onClick={onTriggerScan}
            disabled={isScanning}
            className="inline-flex items-center gap-1.5 rounded-lg bg-cyan-500 px-3 py-1.5 text-xs font-semibold text-slate-950 transition hover:bg-cyan-400 disabled:cursor-not-allowed disabled:opacity-60"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${isScanning ? "animate-spin" : ""}`} />
            {isScanning ? "Scanning..." : "Scan Markets"}
          </button>
        </div>
      </div>
    </header>
  );
}
