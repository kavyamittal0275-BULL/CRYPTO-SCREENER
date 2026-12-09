"""Tests for BreakoutPredictor confluence scoring and risk sizing."""

import numpy as np
import pandas as pd

from app.ml.predictor import BreakoutPredictor
from app.models.schemas import RiskCalculationRequest
from app.pipeline.features import QuantitativeFeatureEngine
from app.services.risk_engine import calculate_position_risk


def _sample_df(n: int = 220) -> pd.DataFrame:
    idx = pd.date_range("2026-01-01", periods=n, freq="1D", tz="UTC")
    base = np.linspace(50.0, 120.0, n)
    return pd.DataFrame(
        {
            "open": base * 0.995,
            "high": base * 1.02,
            "low": base * 0.985,
            "close": base,
            "volume": np.full(n, 5_000_000.0),
        },
        index=idx,
    )


def test_predictor_outputs_valid_confluence_and_cones():
    engine = QuantitativeFeatureEngine()
    df_1d = engine.compute_timeframe_features(_sample_df(220), "1d")
    df_4h = engine.compute_timeframe_features(_sample_df(220), "4h")
    df_3d = engine.compute_timeframe_features(_sample_df(120), "3d")

    predictor = BreakoutPredictor()
    out = predictor.predict_candidate(
        latest_by_tf={"4h": df_4h.iloc[-1], "1d": df_1d.iloc[-1], "3d": df_3d.iloc[-1]},
        df_1d=df_1d,
        oi_24h_pct=18.5,
        oi_7d_pct=24.0,
        funding_rate_pct=-0.005,
    )

    assert 0.0 <= out.confluence_score <= 100.0
    assert len(out.trajectory_cone) == 15
    for pt in out.trajectory_cone:
        assert pt.p10 <= pt.p50 <= pt.p90
    assert out.levels.stop_loss < out.levels.entry_zone_low
    assert out.levels.take_profit_15d > out.levels.take_profit_7d


def test_risk_engine_1_5_pct_sizing():
    res = calculate_position_risk(
        RiskCalculationRequest(
            account_equity_usd=100_000.0,
            risk_per_trade_pct=1.5,
            entry_price=100.0,
            stop_loss_price=94.0,
            take_profit_price=118.0,
            leverage=2.0,
        )
    )
    assert res.risk_amount_usd == 1500.0
    assert res.position_size_units == 250.0
    assert res.position_notional_usd == 25_000.0
    assert res.required_margin_usd == 12_500.0
    assert res.reward_risk_ratio == 3.0
    assert res.liquidation_warning is False
