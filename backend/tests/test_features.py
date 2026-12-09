"""Tests for multi-timeframe quantitative feature engineering."""

import numpy as np
import pandas as pd

from app.pipeline.features import QuantitativeFeatureEngine


def _make_ohlcv(n: int = 240, start_price: float = 100.0, squeeze_tail: bool = True) -> pd.DataFrame:
    rng = np.random.default_rng(42)
    idx = pd.date_range("2026-01-01", periods=n, freq="1D", tz="UTC")
    returns = rng.normal(0.002, 0.025, size=n)
    if squeeze_tail:
        returns[-20:] = rng.normal(0.001, 0.003, size=20)
    close = start_price * np.cumprod(1.0 + returns)
    high = close * (1.0 + np.abs(rng.normal(0.008, 0.004, size=n)))
    low = close * (1.0 - np.abs(rng.normal(0.008, 0.004, size=n)))
    open_px = close * (1.0 + rng.normal(0.0, 0.003, size=n))
    volume = rng.uniform(1_000_000, 3_000_000, size=n)
    volume[-1] *= 3.2  # RVOL spike
    return pd.DataFrame(
        {
            "open": open_px,
            "high": high,
            "low": low,
            "close": close,
            "volume": volume,
            "quote_volume": close * volume,
        },
        index=idx,
    )


def test_feature_engineering_columns_and_squeeze():
    engine = QuantitativeFeatureEngine()
    df = _make_ohlcv(240, squeeze_tail=True)
    btc = _make_ohlcv(240, start_price=80_000.0, squeeze_tail=False)
    eth = _make_ohlcv(240, start_price=3_200.0, squeeze_tail=False)

    feat = engine.compute_timeframe_features(df, "1d", btc_df=btc, eth_df=eth)
    assert not feat.empty
    expected_cols = {
        "bbw_percentile_90d",
        "kc_squeeze_on",
        "rvol_20d",
        "obv_bullish_div",
        "cmf_20",
        "ema_stack_aligned",
        "macd_hist",
        "adx_14",
        "plus_di",
        "minus_di",
        "rsi_14",
        "alpha_btc_7d",
        "alpha_btc_14d",
        "alpha_eth_7d",
        "atr_14",
    }
    assert expected_cols.issubset(set(feat.columns))
    assert float(feat["bbw_percentile_90d"].iloc[-1]) < 25.0
    assert float(feat["rvol_20d"].iloc[-1]) > 2.0
