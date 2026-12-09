"""Multi-timeframe quantitative feature engineering pipeline (4H, 1D, 3D)."""

from __future__ import annotations

from typing import Dict, Optional, Tuple
import numpy as np
import pandas as pd


class QuantitativeFeatureEngine:
    """
    Computes institutional multi-factor quantitative features across 4H, 1D, and 3D timeframes:
      1. Volatility Compression: BBW 90D percentile rank (< 15th pct) + Keltner Channel squeeze.
      2. Volume & Accumulation: RVOL (> 2.0x 20D SMA), OBV bullish divergence, CMF (> 0.15).
      3. Trend & Momentum: EMA 20/50/200 stack, MACD hist expansion > 0, ADX > 20 (+DI > -DI), RSI(14) 52-68.
      4. Derivatives Squeeze Catalysts: OI 24h/7d surge (> +15%) + neutral/negative funding.
      5. Relative Strength vs. BTC & ETH: 7D and 14D Beta-adjusted Alpha.
    """

    def compute_timeframe_features(
        self,
        df: pd.DataFrame,
        timeframe: str,
        btc_df: Optional[pd.DataFrame] = None,
        eth_df: Optional[pd.DataFrame] = None,
    ) -> pd.DataFrame:
        """Enrich OHLCV DataFrame with all technical, volatility, and relative-strength features."""
        if df.empty or len(df) < 35:
            return pd.DataFrame()

        out = df.copy()
        close = out["close"]
        high = out["high"]
        low = out["low"]
        volume = out["volume"]

        # --- 1. Volatility Compression: Bollinger Band Width & Keltner Squeeze ---
        sma20 = close.rolling(20, min_periods=20).mean()
        std20 = close.rolling(20, min_periods=20).std(ddof=0)
        bb_upper = sma20 + 2.0 * std20
        bb_lower = sma20 - 2.0 * std20
        out["bbw"] = ((bb_upper - bb_lower) / sma20.replace(0.0, np.nan)).fillna(0.0)

        # Normalize 90-day lookback window in bars based on timeframe
        bars_90d = {"4h": 540, "1d": 90, "3d": 30}.get(timeframe, 90)
        lookback = min(bars_90d, max(len(out), 20))
        out["bbw_percentile_90d"] = (
            out["bbw"]
            .rolling(window=lookback, min_periods=20)
            .apply(lambda w: float((w <= w[-1]).sum()) / len(w) * 100.0, raw=True)
            .fillna(50.0)
        )

        # True Range & ATR(14) + ATR(20) for Keltner Channel
        prev_close = close.shift(1)
        tr = pd.concat(
            [
                high - low,
                (high - prev_close).abs(),
                (low - prev_close).abs(),
            ],
            axis=1,
        ).max(axis=1)
        out["atr_14"] = tr.ewm(alpha=1 / 14, adjust=False, min_periods=14).mean()
        out["atr_pct"] = (out["atr_14"] / close.replace(0.0, np.nan) * 100.0).fillna(0.0)
        atr20 = tr.ewm(alpha=1 / 20, adjust=False, min_periods=20).mean()
        kc_ema20 = close.ewm(span=20, adjust=False).mean()
        kc_upper = kc_ema20 + 1.5 * atr20
        kc_lower = kc_ema20 - 1.5 * atr20

        # Keltner Squeeze ON when Bollinger Bands sit completely inside Keltner Channels
        out["kc_squeeze_on"] = (bb_upper < kc_upper) & (bb_lower > kc_lower)

        # --- 2. Volume & Accumulation Anomalies ---
        vol_sma_window = {"4h": 120, "1d": 20, "3d": 20}.get(timeframe, 20)
        vol_sma = volume.rolling(vol_sma_window, min_periods=10).mean()
        out["rvol_20d"] = (volume / vol_sma.replace(0.0, np.nan)).fillna(1.0)

        # On-Balance Volume (OBV) & Bullish Divergence
        price_diff = close.diff().fillna(0.0)
        direction = np.where(price_diff > 0, 1.0, np.where(price_diff < 0, -1.0, 0.0))
        out["obv"] = (direction * volume).cumsum()
        out["obv_bullish_div"] = self._detect_obv_bullish_divergence(close, out["obv"], window=15)

        # Chaikin Money Flow (CMF 20)
        hl_range = (high - low).replace(0.0, np.nan)
        mfm = ((close - low) - (high - close)) / hl_range
        mfm = mfm.fillna(0.0)
        mfv = mfm * volume
        out["cmf_20"] = (
            mfv.rolling(20, min_periods=10).sum()
            / volume.rolling(20, min_periods=10).sum().replace(0.0, np.nan)
        ).fillna(0.0)

        # --- 3. Trend & Momentum Alignment ---
        out["ema_20"] = close.ewm(span=20, adjust=False).mean()
        out["ema_50"] = close.ewm(span=50, adjust=False).mean()
        out["ema_200"] = close.ewm(span=200, adjust=False).mean()
        out["ema_stack_aligned"] = (
            (close > out["ema_20"])
            & (out["ema_20"] > out["ema_50"])
            & (out["ema_50"] > out["ema_200"])
        )

        # MACD (12, 26, 9)
        ema12 = close.ewm(span=12, adjust=False).mean()
        ema26 = close.ewm(span=26, adjust=False).mean()
        macd_line = ema12 - ema26
        macd_signal = macd_line.ewm(span=9, adjust=False).mean()
        out["macd_hist"] = macd_line - macd_signal
        out["macd_expanding"] = (out["macd_hist"] > 0.0) & (
            out["macd_hist"] > out["macd_hist"].shift(1).fillna(0.0)
        )

        # ADX(14), +DI, -DI
        adx, plus_di, minus_di = self._compute_adx_di(high, low, close, tr, period=14)
        out["adx_14"] = adx
        out["plus_di"] = plus_di
        out["minus_di"] = minus_di
        out["di_bullish_cross"] = (plus_di > minus_di) & (adx > 20.0)

        # RSI(14) Wilder smoothing
        out["rsi_14"] = self._compute_rsi(close, period=14)
        out["rsi_bull_zone"] = (out["rsi_14"] >= 52.0) & (out["rsi_14"] <= 68.0)

        # --- 4. Relative Strength vs. BTC & ETH (Beta-Adjusted Alpha) ---
        bars_7d = {"4h": 42, "1d": 7, "3d": 3}.get(timeframe, 7)
        bars_14d = {"4h": 84, "1d": 14, "3d": 5}.get(timeframe, 14)

        out["alpha_btc_7d"] = self._compute_beta_alpha(close, btc_df, horizon_bars=bars_7d, beta_bars=bars_14d * 2)
        out["alpha_btc_14d"] = self._compute_beta_alpha(close, btc_df, horizon_bars=bars_14d, beta_bars=bars_14d * 2)
        out["alpha_eth_7d"] = self._compute_beta_alpha(close, eth_df, horizon_bars=bars_7d, beta_bars=bars_14d * 2)

        # Distance from 20-bar high / consolidation breakout proximity
        rolling_high_20 = high.rolling(20, min_periods=10).max()
        rolling_low_20 = low.rolling(20, min_periods=10).min()
        out["dist_to_20bar_high_pct"] = ((close - rolling_high_20) / rolling_high_20.replace(0.0, np.nan) * 100.0).fillna(0.0)
        out["range_position_20"] = (
            (close - rolling_low_20) / (rolling_high_20 - rolling_low_20).replace(0.0, np.nan)
        ).fillna(0.5)

        return out

    @staticmethod
    def _detect_obv_bullish_divergence(
        close: pd.Series, obv: pd.Series, window: int = 15
    ) -> pd.Series:
        """
        True when OBV breaks to a fresh `window`-bar high while price remains in
        consolidation (within <= 1.5% of recent high or making flat/higher low).
        """
        obv_prev_max = obv.shift(1).rolling(window, min_periods=5).max()
        price_prev_max = close.shift(1).rolling(window, min_periods=5).max()
        obv_breakout = obv > obv_prev_max
        price_consolidating = close <= price_prev_max * 1.015
        return (obv_breakout & price_consolidating).fillna(False)

    @staticmethod
    def _compute_rsi(close: pd.Series, period: int = 14) -> pd.Series:
        delta = close.diff()
        gain = delta.clip(lower=0.0)
        loss = (-delta).clip(lower=0.0)
        avg_gain = gain.ewm(alpha=1 / period, adjust=False, min_periods=period).mean()
        avg_loss = loss.ewm(alpha=1 / period, adjust=False, min_periods=period).mean()
        rs = avg_gain / avg_loss.replace(0.0, np.nan)
        rsi = 100.0 - (100.0 / (1.0 + rs))
        return rsi.fillna(50.0)

    @staticmethod
    def _compute_adx_di(
        high: pd.Series,
        low: pd.Series,
        close: pd.Series,
        tr: pd.Series,
        period: int = 14,
    ) -> Tuple[pd.Series, pd.Series, pd.Series]:
        up_move = high.diff()
        down_move = -low.diff()

        plus_dm = pd.Series(
            np.where((up_move > down_move) & (up_move > 0), up_move, 0.0),
            index=high.index,
        )
        minus_dm = pd.Series(
            np.where((down_move > up_move) & (down_move > 0), down_move, 0.0),
            index=high.index,
        )

        atr = tr.ewm(alpha=1 / period, adjust=False, min_periods=period).mean().replace(0.0, np.nan)
        plus_di = 100.0 * (plus_dm.ewm(alpha=1 / period, adjust=False, min_periods=period).mean() / atr)
        minus_di = 100.0 * (minus_dm.ewm(alpha=1 / period, adjust=False, min_periods=period).mean() / atr)

        di_sum = (plus_di + minus_di).replace(0.0, np.nan)
        dx = 100.0 * (plus_di - minus_di).abs() / di_sum
        adx = dx.ewm(alpha=1 / period, adjust=False, min_periods=period).mean()

        return adx.fillna(15.0), plus_di.fillna(20.0), minus_di.fillna(20.0)

    @staticmethod
    def _compute_beta_alpha(
        asset_close: pd.Series,
        benchmark_df: Optional[pd.DataFrame],
        horizon_bars: int,
        beta_bars: int,
    ) -> pd.Series:
        """
        Compute Beta-adjusted Alpha:
          alpha_t = R_asset(t-h..t) - beta * R_bench(t-h..t)
        where beta = Cov(r_asset, r_bench) / Var(r_bench) over rolling `beta_bars`.
        """
        if benchmark_df is None or benchmark_df.empty or "close" not in benchmark_df.columns:
            return pd.Series(0.0, index=asset_close.index)

        bench_close = benchmark_df["close"].reindex(asset_close.index).ffill()
        r_asset_1 = asset_close.pct_change().fillna(0.0)
        r_bench_1 = bench_close.pct_change().fillna(0.0)

        cov = r_asset_1.rolling(beta_bars, min_periods=10).cov(r_bench_1)
        var = r_bench_1.rolling(beta_bars, min_periods=10).var().replace(0.0, np.nan)
        beta = (cov / var).clip(0.2, 3.0).fillna(1.0)

        r_asset_h = asset_close.pct_change(horizon_bars).fillna(0.0)
        r_bench_h = bench_close.pct_change(horizon_bars).fillna(0.0)
        return ((r_asset_h - beta * r_bench_h) * 100.0).fillna(0.0)

    @staticmethod
    def score_technical_confluence(latest_by_tf: Dict[str, pd.Series]) -> float:
        """
        Compute the 0-100 Technical Squeeze & Momentum Score (30% weight in final Confluence Score)
        aggregated across 4H (30%), 1D (45%), and 3D (25%).
        """
        weights = {"4h": 0.30, "1d": 0.45, "3d": 0.25}
        total_weight = 0.0
        weighted_score = 0.0

        for tf, w in weights.items():
            row = latest_by_tf.get(tf)
            if row is None:
                continue
            pts = 0.0
            # Volatility compression (max 30 pts)
            bbw_pct = float(row.get("bbw_percentile_90d", 50.0))
            if bbw_pct < 15.0:
                pts += 20.0 * (1.0 - bbw_pct / 15.0) + 5.0
            elif bbw_pct < 30.0:
                pts += 8.0
            if bool(row.get("kc_squeeze_on", False)):
                pts += 10.0

            # Trend & EMA stack (max 25 pts)
            if bool(row.get("ema_stack_aligned", False)):
                pts += 20.0
            elif float(row.get("close", 0.0)) > float(row.get("ema_50", 0.0)):
                pts += 10.0

            # Momentum & ADX/DI (max 25 pts)
            if bool(row.get("macd_expanding", False)):
                pts += 10.0
            if bool(row.get("di_bullish_cross", False)):
                pts += 10.0
            rsi = float(row.get("rsi_14", 50.0))
            if 52.0 <= rsi <= 68.0:
                pts += 10.0
            elif 48.0 <= rsi < 52.0 or 68.0 < rsi <= 74.0:
                pts += 4.0

            # Relative strength vs BTC (max 15 pts)
            alpha_7d = float(row.get("alpha_btc_7d", 0.0))
            if alpha_7d > 5.0:
                pts += 15.0
            elif alpha_7d > 0.0:
                pts += 8.0

            weighted_score += min(pts, 100.0) * w
            total_weight += w

        if total_weight == 0.0:
            return 0.0
        return round(min(weighted_score / total_weight, 100.0), 2)

    @staticmethod
    def score_derivatives_and_volume(
        latest_1d: Optional[pd.Series],
        oi_24h_pct: float = 0.0,
        oi_7d_pct: float = 0.0,
        funding_rate_pct: float = 0.0,
    ) -> float:
        """
        Compute the 0-100 Derivatives & Volume Anomaly Score (20% weight in Confluence Score).
        """
        pts = 0.0
        if latest_1d is not None:
            rvol = float(latest_1d.get("rvol_20d", 1.0))
            if rvol >= 2.0:
                pts += min(30.0, 20.0 + (rvol - 2.0) * 5.0)
            elif rvol >= 1.4:
                pts += 12.0

            if bool(latest_1d.get("obv_bullish_div", False)):
                pts += 18.0

            cmf = float(latest_1d.get("cmf_20", 0.0))
            if cmf >= 0.15:
                pts += min(17.0, 12.0 + (cmf - 0.15) * 25.0)
            elif cmf > 0.05:
                pts += 7.0

        # Derivatives squeeze catalyst: OI surge (> +15%) + neutral/negative funding
        oi_surge = max(oi_24h_pct, oi_7d_pct)
        if oi_surge >= 15.0:
            pts += min(22.0, 15.0 + (oi_surge - 15.0) * 0.25)
        elif oi_surge >= 7.0:
            pts += 9.0

        if funding_rate_pct <= 0.0:
            pts += 13.0  # Shorts paying / negative funding = short squeeze fuel
        elif funding_rate_pct <= 0.01:
            pts += 8.0   # Neutral funding (not overcrowded)
        elif funding_rate_pct > 0.03:
            pts -= 8.0   # Crowded long penalty

        return round(float(np.clip(pts, 0.0, 100.0)), 2)

    @staticmethod
    def extract_tabular_feature_vector(
        latest_by_tf: Dict[str, pd.Series],
        oi_24h_pct: float = 0.0,
        oi_7d_pct: float = 0.0,
        funding_rate_pct: float = 0.0,
    ) -> Dict[str, float]:
        """Flatten 4H, 1D, 3D indicators and derivatives telemetry into an ML feature vector."""
        features: Dict[str, float] = {
            "oi_change_24h_pct": float(oi_24h_pct),
            "oi_change_7d_pct": float(oi_7d_pct),
            "funding_rate_pct": float(funding_rate_pct),
        }
        cols = [
            "bbw_percentile_90d",
            "kc_squeeze_on",
            "rvol_20d",
            "obv_bullish_div",
            "cmf_20",
            "ema_stack_aligned",
            "macd_hist",
            "macd_expanding",
            "adx_14",
            "plus_di",
            "minus_di",
            "rsi_14",
            "atr_pct",
            "alpha_btc_7d",
            "alpha_btc_14d",
            "alpha_eth_7d",
            "dist_to_20bar_high_pct",
            "range_position_20",
        ]
        for tf in ("4h", "1d", "3d"):
            row = latest_by_tf.get(tf)
            for col in cols:
                val = 0.0 if row is None else float(row.get(col, 0.0))
                features[f"{tf}_{col}"] = val
        return features
