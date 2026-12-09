"""First-passage triple-barrier labeling for 7D (+12%/-6%) and 15D (+25%/-10%) horizons."""

from __future__ import annotations

from dataclasses import dataclass
import numpy as np
import pandas as pd


@dataclass(frozen=True)
class BarrierSpec:
    horizon_bars: int
    upper_pct: float
    lower_pct: float


BARRIER_7D = BarrierSpec(horizon_bars=7, upper_pct=0.12, lower_pct=-0.06)
BARRIER_15D = BarrierSpec(horizon_bars=15, upper_pct=0.25, lower_pct=-0.10)


def compute_first_passage_labels(
    df: pd.DataFrame,
    spec: BarrierSpec,
) -> pd.DataFrame:
    """
    For each bar t on daily OHLCV data, evaluate whether price hits the upside target
    (`+upper_pct` using intraday high) BEFORE hitting the drawdown invalidation
    (`lower_pct` using intraday low) within `horizon_bars`.

    Returns DataFrame indexed like `df` with columns:
      - `label`: 1 if upside barrier hit strictly first, 0 otherwise, NaN if insufficient future bars
      - `event_end_idx`: integer positional index where the barrier touched or horizon expired (for purging)
      - `realized_return_pct`: return at horizon end
    """
    n = len(df)
    highs = df["high"].to_numpy(dtype=float)
    lows = df["low"].to_numpy(dtype=float)
    closes = df["close"].to_numpy(dtype=float)

    labels = np.full(n, np.nan, dtype=float)
    event_end = np.full(n, -1, dtype=int)
    realized_ret = np.full(n, np.nan, dtype=float)

    for i in range(n - spec.horizon_bars):
        entry = closes[i]
        if entry <= 0:
            continue

        upper_px = entry * (1.0 + spec.upper_pct)
        lower_px = entry * (1.0 + spec.lower_pct)

        outcome = 0.0
        end_j = i + spec.horizon_bars

        for j in range(i + 1, i + spec.horizon_bars + 1):
            hit_down = lows[j] <= lower_px
            hit_up = highs[j] >= upper_px

            # Conservative tie-breaking: if both barriers touched on same bar, treat stop as hit first
            if hit_down:
                outcome = 0.0
                end_j = j
                break
            if hit_up:
                outcome = 1.0
                end_j = j
                break

        labels[i] = outcome
        event_end[i] = end_j
        realized_ret[i] = (closes[i + spec.horizon_bars] - entry) / entry

    return pd.DataFrame(
        {
            "label": labels,
            "event_end_idx": event_end,
            "realized_return_pct": realized_ret,
        },
        index=df.index,
    )
