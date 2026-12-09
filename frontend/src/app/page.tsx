"use client";

import { useEffect, useState } from "react";
import { BreakoutChart } from "@/components/BreakoutChart";
import { GeminiThesisPanel } from "@/components/GeminiThesisPanel";
import { HeaderBar } from "@/components/HeaderBar";
import { LeaderboardTable } from "@/components/LeaderboardTable";
import { RiskCalculator } from "@/components/RiskCalculator";
import { WatchlistGrid } from "@/components/WatchlistGrid";
import {
  fetchPairChart,
  fetchScreenerCandidates,
  triggerManualScan,
} from "@/lib/api";
import { generateSyntheticChartSeries, getDemoScanData } from "@/lib/mockData";
import {
  BreakoutCandidate,
  ChartSeriesResponse,
  ScreenerScanResponse,
  Timeframe,
} from "@/types/quant";

export default function ScreenerDashboardPage() {
  const initialScan = getDemoScanData();
  const [scanData, setScanData] = useState<ScreenerScanResponse>(initialScan);
  const [selectedCandidate, setSelectedCandidate] = useState<BreakoutCandidate>(
    initialScan.candidates[0]
  );
  const [timeframe, setTimeframe] = useState<Timeframe>("1d");
  const [chartData, setChartData] = useState<ChartSeriesResponse>(() =>
    generateSyntheticChartSeries(initialScan.candidates[0], "1d")
  );
  const [isLiveBackend, setIsLiveBackend] = useState(false);
  const [isScanning, setIsScanning] = useState(false);

  // Initial load from FastAPI (falls back cleanly if offline)
  useEffect(() => {
    let active = true;
    fetchScreenerCandidates(20).then(({ data, isLiveBackend: live }) => {
      if (!active || data.candidates.length === 0) return;
      setScanData(data);
      setIsLiveBackend(live);
      setSelectedCandidate(data.candidates[0]);
    });
    return () => {
      active = false;
    };
  }, []);

  // Load chart whenever candidate or timeframe changes
  useEffect(() => {
    let active = true;
    fetchPairChart(selectedCandidate, timeframe).then(({ data }) => {
      if (active) setChartData(data);
    });
    return () => {
      active = false;
    };
  }, [selectedCandidate, timeframe]);

  async function handleTriggerScan() {
    setIsScanning(true);
    try {
      const { data, isLiveBackend: live } = await triggerManualScan(250);
      if (data.candidates.length > 0) {
        setScanData(data);
        setIsLiveBackend(live);
        setSelectedCandidate(data.candidates[0]);
      }
    } finally {
      setIsScanning(false);
    }
  }

  return (
    <div className="min-h-screen bg-[#060911] text-slate-100">
      <HeaderBar
        regime={scanData.market_regime}
        btcPrice={scanData.btc_price}
        ethPrice={scanData.eth_price}
        universeScanned={scanData.universe_scanned}
        liquidPairs={scanData.liquid_pairs_count}
        scannedAt={scanData.scanned_at}
        isLiveBackend={isLiveBackend}
        isScanning={isScanning}
        onTriggerScan={handleTriggerScan}
      />

      <main className="mx-auto max-w-[1600px] space-y-6 px-4 py-6 sm:px-6">
        {/* Top 10 Breakout Watchlist Cards */}
        <WatchlistGrid
          candidates={scanData.candidates}
          selectedSymbol={selectedCandidate.symbol}
          onSelect={setSelectedCandidate}
        />

        {/* Interactive Chart + Risk Calculator & Gemini Thesis */}
        <section className="grid grid-cols-1 gap-5 xl:grid-cols-12">
          <div className="xl:col-span-8">
            <BreakoutChart
              candidate={selectedCandidate}
              chartData={chartData}
              timeframe={timeframe}
              onTimeframeChange={setTimeframe}
            />
          </div>
          <div className="space-y-5 xl:col-span-4">
            <RiskCalculator candidate={selectedCandidate} />
            <GeminiThesisPanel
              candidate={selectedCandidate}
              marketRegime={scanData.market_regime}
            />
          </div>
        </section>

        {/* Top 20 Screener Leaderboard */}
        <LeaderboardTable
          candidates={scanData.candidates}
          selectedSymbol={selectedCandidate.symbol}
          onSelect={setSelectedCandidate}
        />
      </main>
    </div>
  );
}
