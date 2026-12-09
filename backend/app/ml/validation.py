"""Purged K-Fold Walk-Forward Validation with Embargo to eliminate look-ahead bias."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Dict, Iterator, List, Tuple

import numpy as np
import pandas as pd
from sklearn.metrics import brier_score_loss, log_loss, roc_auc_score


@dataclass(frozen=True)
class FoldMetrics:
    fold: int
    train_size: int
    test_size: int
    purged_samples: int
    roc_auc: float
    log_loss_val: float
    brier_score: float


class PurgedKFoldTimeSeriesSplit:
    """
    Time-ordered K-Fold splitter with label purging and post-test embargo.

    1. Training samples whose forward label window (`[t, event_end_idx[t]]`) overlaps
       the test window `[test_start, test_end]` are purged to prevent leakage.
    2. An embargo period immediately after each test fold is also excluded from training
       if training contains future blocks (for full purged K-fold) or enforced between
       expanding walk-forward blocks.
    """

    def __init__(
        self,
        n_splits: int = 5,
        embargo_bars: int = 5,
        walk_forward_only: bool = True,
    ) -> None:
        if n_splits < 2:
            raise ValueError("n_splits must be >= 2")
        self.n_splits = n_splits
        self.embargo_bars = embargo_bars
        self.walk_forward_only = walk_forward_only

    def split(
        self,
        n_samples: int,
        event_end_indices: np.ndarray,
    ) -> Iterator[Tuple[np.ndarray, np.ndarray, int]]:
        """Yield `(train_idx, test_idx, purged_count)` tuples."""
        indices = np.arange(n_samples)
        if self.walk_forward_only:
            # Expanding-window walk-forward across n_splits + 1 segments
            block_size = n_samples // (self.n_splits + 1)
            if block_size < 10:
                raise ValueError("Insufficient samples for walk-forward split")

            for fold in range(self.n_splits):
                test_start = (fold + 1) * block_size
                test_end = (
                    (fold + 2) * block_size if fold < self.n_splits - 1 else n_samples
                )
                test_idx = indices[test_start:test_end]

                raw_train = indices[:test_start]
                # Purge any training sample whose label span extends into or past test_start - embargo
                purge_cutoff = test_start - self.embargo_bars
                keep_mask = event_end_indices[raw_train] < purge_cutoff
                train_idx = raw_train[keep_mask]
                purged = int(len(raw_train) - len(train_idx))
                if len(train_idx) > 0 and len(test_idx) > 0:
                    yield train_idx, test_idx, purged
        else:
            # Standard Purged K-Fold across contiguous time blocks
            folds = np.array_split(indices, self.n_splits)
            for test_idx in folds:
                test_start, test_end = int(test_idx[0]), int(test_idx[-1])
                train_mask = np.ones(n_samples, dtype=bool)
                train_mask[test_start : test_end + 1] = False

                # Purge preceding samples overlapping test_start
                overlap_before = (indices < test_start) & (
                    event_end_indices >= test_start
                )
                # Embargo following samples immediately after test_end
                embargo_after = (indices > test_end) & (
                    indices <= test_end + self.embargo_bars
                )
                purged_mask = overlap_before | embargo_after
                train_mask &= ~purged_mask

                train_idx = indices[train_mask]
                purged = int(purged_mask.sum())
                if len(train_idx) > 0 and len(test_idx) > 0:
                    yield train_idx, test_idx, purged


def run_walk_forward_validation(
    X: pd.DataFrame,
    y: pd.Series,
    event_end_indices: np.ndarray,
    fit_predict_fn: Callable[[pd.DataFrame, pd.Series, pd.DataFrame], np.ndarray],
    n_splits: int = 5,
    embargo_bars: int = 5,
) -> Dict[str, object]:
    """Execute strict Purged Walk-Forward Validation and aggregate out-of-sample metrics."""
    splitter = PurgedKFoldTimeSeriesSplit(
        n_splits=n_splits, embargo_bars=embargo_bars, walk_forward_only=True
    )
    fold_results: List[FoldMetrics] = []
    oof_probs = np.full(len(X), np.nan, dtype=float)

    for fold_num, (train_idx, test_idx, purged) in enumerate(
        splitter.split(len(X), event_end_indices), start=1
    ):
        X_train, y_train = X.iloc[train_idx], y.iloc[train_idx]
        X_test, y_test = X.iloc[test_idx], y.iloc[test_idx]

        probs = np.clip(fit_predict_fn(X_train, y_train, X_test), 1e-5, 1.0 - 1e-5)
        oof_probs[test_idx] = probs

        if len(np.unique(y_test)) > 1:
            auc = float(roc_auc_score(y_test, probs))
        else:
            auc = 0.5
        ll = float(log_loss(y_test, probs, labels=[0, 1]))
        bs = float(brier_score_loss(y_test, probs))

        fold_results.append(
            FoldMetrics(
                fold=fold_num,
                train_size=len(train_idx),
                test_size=len(test_idx),
                purged_samples=purged,
                roc_auc=round(auc, 4),
                log_loss_val=round(ll, 4),
                brier_score=round(bs, 4),
            )
        )

    mean_auc = float(np.mean([f.roc_auc for f in fold_results])) if fold_results else 0.5
    mean_brier = float(np.mean([f.brier_score for f in fold_results])) if fold_results else 0.25

    return {
        "folds": fold_results,
        "mean_oof_roc_auc": round(mean_auc, 4),
        "mean_oof_brier_score": round(mean_brier, 4),
        "oof_probabilities": oof_probs,
    }
