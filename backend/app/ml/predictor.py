"""ML Inference Module (`predictor.py`): Confluence Scoring, P10/P50/P90 cones, and ATR levels."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

from app.config import get_settings
from app.ml.sequence_model import TrajectoryQuantileForecaster
from app.ml.tabular_models import DualHorizonTabularEnsemble
from app.models.schemas import (
    HorizonForecast,
    QuantilePoint,
    TradeLevels,
)
from app.pipeline.features import QuantitativeFeatureEngine


@dataclass(slots=True)
class PredictionOutput:
    """Complete inference output for a candidate instrument."""

    confluence_score: float
    ml_component_score: float
    technical_component_score: float
    derivatives_component_score: float
    forecast_7d: HorizonForecast
    forecast_15d: HorizonForecast
    trajectory_cone: List[QuantilePoint]
    levels: TradeLevels
    catalysts: List[str]


class BreakoutPredictor:
    """
    Combines Dual-Horizon LightGBM/XGBoost probabilities (50%),
    Multi-Timeframe Technical Squeeze/Momentum Score (30%),
    and Derivatives/Volume Anomaly Score (20%) into a unified 0-100 Confluence Score,
    with P10/P50/P90 trajectory cones and ATR-based risk/reward execution levels.
    """

    def __init__(self, model_dir: Optional[str] = None) -> None:
        settings = get_settings()
        artifact_dir = model_dir or settings.MODEL_ARTIFACT_DIR
        self.weight_ml = settings.WEIGHT_ML
        self.weight_tech = settings.WEIGHT_TECH
        self.weight_deriv = settings.WEIGHT_DERIV

        self.tabular = DualHorizonTabularEnsemble(model_dir=artifact_dir)
        self.tabular.load()
        self.trajectory = TrajectoryQuantileForecaster(model_dir=artifact_dir)

    def predict_candidate(
        self,
        latest_by_tf: Dict[str, pd.Series],
        df_1d: pd.DataFrame,
        oi_24h_pct: float = 0.0,
        oi_7d_pct: float = 0.0,
        funding_rate_pct: float = 0.0,
        reference_time: Optional[datetime] = None,
    ) -> PredictionOutput:
        """Run full dual-horizon inference, cone generation, and ATR trade level construction."""
        latest_1d = latest_by_tf["1d"]
        current_price = float(latest_1d["close"])
        atr_14 = float(latest_1d.get("atr_14", current_price * 0.04))
        atr_pct = float(latest_1d.get("atr_pct", 4.0))

        # 1. Tabular feature vector & ML probabilities
        feat_vec = QuantitativeFeatureEngine.extract_tabular_feature_vector(
            latest_by_tf=latest_by_tf,
            oi_24h_pct=oi_24h_pct,
            oi_7d_pct=oi_7d_pct,
            funding_rate_pct=funding_rate_pct,
        )
        prob_7d, prob_15d = self.tabular.predict_proba(feat_vec)
        ml_score = round(((0.55 * prob_7d + 0.45 * prob_15d) * 100.0), 2)

        # 2. Technical & Derivatives/Volume component scores
        tech_score = QuantitativeFeatureEngine.score_technical_confluence(latest_by_tf)
        deriv_score = QuantitativeFeatureEngine.score_derivatives_and_volume(
            latest_1d=latest_1d,
            oi_24h_pct=oi_24h_pct,
            oi_7d_pct=oi_7d_pct,
            funding_rate_pct=funding_rate_pct,
        )

        # 3. Composite Breakout Confluence Score (50% ML / 30% Tech / 20% Deriv)
        confluence = round(
            float(
                np.clip(
                    self.weight_ml * ml_score
                    + self.weight_tech * tech_score
                    + self.weight_deriv * deriv_score,
                    0.0,
                    100.0,
                )
            ),
            2,
        )

        # 4. 15-Day P10/P50/P90 trajectory cone
        seq_input = self._build_sequence_tensor(df_1d)
        raw_cone = self.trajectory.forecast_price_cone(
            seq_features=seq_input,
            current_price=current_price,
            atr_pct_1d=atr_pct,
            prob_7d=prob_7d,
            prob_15d=prob_15d,
        )

        base_dt = reference_time or datetime.now(timezone.utc)
        cone_points = [
            QuantilePoint(
                day_offset=day,
                time=int((base_dt + timedelta(days=day)).timestamp()),
                p10=p10,
                p50=p50,
                p90=p90,
            )
            for day, p10, p50, p90 in raw_cone
        ]

        day7 = cone_points[6]
        day15 = cone_points[14]

        forecast_7d = HorizonForecast(
            horizon_days=7,
            upside_probability=prob_7d,
            target_return_pct=12.0,
            max_drawdown_pct=-6.0,
            p10_price=day7.p10,
            p50_price=day7.p50,
            p90_price=day7.p90,
            expected_return_p50_pct=round(((day7.p50 - current_price) / current_price) * 100.0, 2),
        )
        forecast_15d = HorizonForecast(
            horizon_days=15,
            upside_probability=prob_15d,
            target_return_pct=25.0,
            max_drawdown_pct=-10.0,
            p10_price=day15.p10,
            p50_price=day15.p50,
            p90_price=day15.p90,
            expected_return_p50_pct=round(((day15.p50 - current_price) / current_price) * 100.0, 2),
        )

        # 5. ATR-based Entry Zones, Stop-Loss, Take-Profit, and S/R levels
        levels = self._compute_trade_levels(
            df_1d=df_1d,
            current_price=current_price,
            atr_14=atr_14,
            day7=day7,
            day15=day15,
        )

        # 6. Human-readable key quantitative catalysts
        catalysts = self._extract_catalysts(
            latest_by_tf=latest_by_tf,
            oi_24h_pct=oi_24h_pct,
            oi_7d_pct=oi_7d_pct,
            funding_rate_pct=funding_rate_pct,
        )

        return PredictionOutput(
            confluence_score=confluence,
            ml_component_score=ml_score,
            technical_component_score=tech_score,
            derivatives_component_score=deriv_score,
            forecast_7d=forecast_7d,
            forecast_15d=forecast_15d,
            trajectory_cone=cone_points,
            levels=levels,
            catalysts=catalysts,
        )

    @staticmethod
    def _build_sequence_tensor(df_1d: pd.DataFrame, seq_len: int = 30) -> Optional[np.ndarray]:
        cols = [
            "bbw_percentile_90d",
            "rvol_20d",
            "cmf_20",
            "macd_hist",
            "adx_14",
            "plus_di",
            "minus_di",
            "rsi_14",
            "atr_pct",
            "alpha_btc_7d",
            "dist_to_20bar_high_pct",
            "range_position_20",
        ]
        if len(df_1d) < seq_len or any(c not in df_1d.columns for c in cols):
            return None
        arr = df_1d[cols].tail(seq_len).to_numpy(dtype=np.float32)
        arr = np.nan_to_num(arr, nan=0.0, posinf=0.0, neginf=0.0)
        # Mild standardization for neural stability
        mean = arr.mean(axis=0, keepdims=True)
        std = np.where(arr.std(axis=0, keepdims=True) < 1e-6, 1.0, arr.std(axis=0, keepdims=True))
        return (arr - mean) / std

    @staticmethod
    def _compute_trade_levels(
        df_1d: pd.DataFrame,
        current_price: float,
        atr_14: float,
        day7: QuantilePoint,
        day15: QuantilePoint,
    ) -> TradeLevels:
        atr_safe = max(atr_14, current_price * 0.015)

        entry_low = round(max(current_price - 0.35 * atr_safe, current_price * 0.96), 6)
        entry_high = round(current_price + 0.15 * atr_safe, 6)

        # Invalidation below recent swing low or 1.4x ATR, capped at ~7.5% drawdown for 2:1+ R:R
        recent_swing_low = float(df_1d["low"].tail(10).min())
        atr_stop = current_price - 1.4 * atr_safe
        stop_loss = round(max(min(atr_stop, recent_swing_low * 0.992), current_price * 0.915), 6)

        risk_per_unit = max(current_price - stop_loss, current_price * 0.02)

        tp_7d = round(max(day7.p90 * 0.97, current_price * 1.12, current_price + 2.1 * risk_per_unit), 6)
        tp_15d = round(max(day15.p90 * 0.98, current_price * 1.25, current_price + 3.2 * risk_per_unit), 6)

        rr_7d = round((tp_7d - current_price) / risk_per_unit, 2)
        rr_15d = round((tp_15d - current_price) / risk_per_unit, 2)

        support_1 = round(float(df_1d["low"].tail(20).quantile(0.25)), 6)
        support_2 = round(float(df_1d["low"].tail(45).min()), 6)
        res_1 = round(float(df_1d["high"].tail(20).max()), 6)
        res_2 = round(max(res_1 * 1.08, tp_7d), 6)

        return TradeLevels(
            entry_zone_low=entry_low,
            entry_zone_high=entry_high,
            stop_loss=stop_loss,
            take_profit_7d=tp_7d,
            take_profit_15d=tp_15d,
            risk_reward_7d=rr_7d,
            risk_reward_15d=rr_15d,
            support_zones=sorted({support_2, support_1}),
            resistance_zones=sorted({res_1, res_2}),
        )

    @staticmethod
    def _extract_catalysts(
        latest_by_tf: Dict[str, pd.Series],
        oi_24h_pct: float,
        oi_7d_pct: float,
        funding_rate_pct: float,
    ) -> List[str]:
        catalysts: List[str] = []
        r1d = latest_by_tf.get("1d")
        r4h = latest_by_tf.get("4h")

        if r1d is not None:
            bbw_pct = float(r1d.get("bbw_percentile_90d", 50.0))
            if bbw_pct < 15.0:
                catalysts.append(f"1D BBW Squeeze ({bbw_pct:.1f}th pct)")
            if bool(r1d.get("kc_squeeze_on", False)):
                catalysts.append("Keltner Channel Compression")
            rvol = float(r1d.get("rvol_20d", 1.0))
            if rvol >= 2.0:
                catalysts.append(f"RVOL Expansion {rvol:.1f}x")
            if bool(r1d.get("obv_bullish_div", False)):
                catalysts.append("OBV Bullish Divergence")
            if float(r1d.get("cmf_20", 0.0)) >= 0.15:
                catalysts.append(f"Strong Accumulation CMF {float(r1d['cmf_20']):.2f}")
            if bool(r1d.get("ema_stack_aligned", False)):
                catalysts.append("1D EMA 20/50/200 Bull Stack")
            if bool(r1d.get("di_bullish_cross", False)):
                catalysts.append(f"ADX {float(r1d.get('adx_14', 0.0)):.1f} (+DI > -DI)")
            alpha7 = float(r1d.get("alpha_btc_7d", 0.0))
            if alpha7 >= 4.0:
                catalysts.append(f"+{alpha7:.1f}% 7D Beta-Alpha vs BTC")

        if r4h is not None and bool(r4h.get("kc_squeeze_on", False)):
            catalysts.append("4H Volatility Coil")

        if max(oi_24h_pct, oi_7d_pct) >= 15.0 and funding_rate_pct <= 0.01:
            catalysts.append(
                f"OI Surge +{max(oi_24h_pct, oi_7d_pct):.1f}% w/ {funding_rate_pct:+.3f}% Funding"
            )
        elif funding_rate_pct < 0.0:
            catalysts.append(f"Negative Funding ({funding_rate_pct:+.3f}%) Short-Squeeze Bias")

        return catalysts[:6] if catalysts else ["Multi-Timeframe Momentum Alignment"]
