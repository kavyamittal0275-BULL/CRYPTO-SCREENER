"""Tests for first-passage labeling and Purged K-Fold Walk-Forward Validation."""

import numpy as np
import pandas as pd

from app.ml.labeling import BARRIER_7D, BARRIER_15D, compute_first_passage_labels
from app.ml.validation import PurgedKFoldTimeSeriesSplit


def test_first_passage_labeling_barrier_order():
    idx = pd.date_range("2026-01-01", periods=30, freq="1D", tz="UTC")
    closes = np.full(30, 100.0)
    highs = np.full(30, 101.0)
    lows = np.full(30, 99.0)

    # Bar 0 hits +13% on bar 3 before any -6% drawdown -> label 1
    highs[3] = 113.0
    # Bar 5 hits -7% on bar 6 before +12% -> label 0
    lows[6] = 93.0
    highs[8] = 120.0

    df = pd.DataFrame({"open": closes, "high": highs, "low": lows, "close": closes}, index=idx)
    out7 = compute_first_passage_labels(df, BARRIER_7D)
    out15 = compute_first_passage_labels(df, BARRIER_15D)

    assert out7["label"].iloc[0] == 1.0
    assert out7["event_end_idx"].iloc[0] == 3
    assert out7["label"].iloc[5] == 0.0
    assert out7["event_end_idx"].iloc[5] == 6
    assert np.isnan(out15["label"].iloc[-1])


def test_purged_walk_forward_prevents_overlap():
    n = 150
    # Each sample's label spans 10 bars forward
    event_end = np.minimum(np.arange(n) + 10, n - 1)
    splitter = PurgedKFoldTimeSeriesSplit(n_splits=4, embargo_bars=5, walk_forward_only=True)

    for train_idx, test_idx, purged in splitter.split(n, event_end):
        assert purged > 0
        test_start = int(test_idx[0])
        # No training sample's label window may cross into test_start - embargo
        assert np.all(event_end[train_idx] < test_start - 5)
        assert int(train_idx[-1]) < test_start
