"""LightGBM + XGBoost dual-horizon ensemble classifier for 7D & 15D breakout probabilities."""

from __future__ import annotations

from pathlib import Path
import pickle
from typing import Dict, List, Optional, Tuple

import lightgbm as lgb
import numpy as np
import pandas as pd
import xgboost as xgb


class DualHorizonTabularEnsemble:
    """
    Trains and runs inference with LightGBM + XGBoost ensembles for:
      - 7-Day Breakout Probability: P(>= +12% before -6% drawdown)
      - 15-Day Breakout Probability: P(>= +25% before -10% drawdown)
    """

    def __init__(self, model_dir: str | Path = "artifacts/models") -> None:
        self.model_dir = Path(model_dir)
        self.feature_names: List[str] = []
        self.models_7d: Optional[Tuple[lgb.LGBMClassifier, xgb.XGBClassifier]] = None
        self.models_15d: Optional[Tuple[lgb.LGBMClassifier, xgb.XGBClassifier]] = None

    @staticmethod
    def _build_pair() -> Tuple[lgb.LGBMClassifier, xgb.XGBClassifier]:
        lgbm = lgb.LGBMClassifier(
            n_estimators=320,
            learning_rate=0.03,
            num_leaves=31,
            max_depth=6,
            subsample=0.8,
            colsample_bytree=0.8,
            reg_alpha=0.5,
            reg_lambda=1.0,
            random_state=42,
            n_jobs=-1,
            verbose=-1,
        )
        xgbm = xgb.XGBClassifier(
            n_estimators=320,
            learning_rate=0.03,
            max_depth=5,
            subsample=0.8,
            colsample_bytree=0.8,
            reg_alpha=0.5,
            reg_lambda=1.5,
            eval_metric="logloss",
            random_state=42,
            n_jobs=-1,
        )
        return lgbm, xgbm

    def fit(
        self,
        X: pd.DataFrame,
        y_7d: pd.Series,
        y_15d: pd.Series,
    ) -> None:
        """Fit both 7D and 15D LightGBM+XGBoost ensembles on aligned clean rows."""
        self.feature_names = list(X.columns)

        valid_7 = y_7d.notna()
        lgb7, xgb7 = self._build_pair()
        lgb7.fit(X.loc[valid_7], y_7d.loc[valid_7].astype(int))
        xgb7.fit(X.loc[valid_7], y_7d.loc[valid_7].astype(int))
        self.models_7d = (lgb7, xgb7)

        valid_15 = y_15d.notna()
        lgb15, xgb15 = self._build_pair()
        lgb15.fit(X.loc[valid_15], y_15d.loc[valid_15].astype(int))
        xgb15.fit(X.loc[valid_15], y_15d.loc[valid_15].astype(int))
        self.models_15d = (lgb15, xgb15)

    def predict_proba(self, feature_row: Dict[str, float]) -> Tuple[float, float]:
        """
        Return `(prob_7d, prob_15d)` in `[0.0, 1.0]`.
        Falls back to a calibrated logistic factor score if trained artifacts are not loaded.
        """
        if self.models_7d is not None and self.models_15d is not None and self.feature_names:
            aligned = pd.DataFrame(
                [[float(feature_row.get(col, 0.0)) for col in self.feature_names]],
                columns=self.feature_names,
            )
            lgb7, xgb7 = self.models_7d
            p7 = 0.55 * float(lgb7.predict_proba(aligned)[0, 1]) + 0.45 * float(
                xgb7.predict_proba(aligned)[0, 1]
            )

            lgb15, xgb15 = self.models_15d
            p15 = 0.55 * float(lgb15.predict_proba(aligned)[0, 1]) + 0.45 * float(
                xgb15.predict_proba(aligned)[0, 1]
            )
            return round(float(np.clip(p7, 0.02, 0.98)), 4), round(
                float(np.clip(p15, 0.02, 0.98)), 4
            )

        return self._cold_start_prior(feature_row)

    @staticmethod
    def _cold_start_prior(f: Dict[str, float]) -> Tuple[float, float]:
        """
        Calibrated multi-factor logistic prior used when offline model weights are not yet trained.
        """
        bbw_rank = float(f.get("1d_bbw_percentile_90d", 50.0))
        squeeze = 1.0 if f.get("1d_kc_squeeze_on", 0.0) > 0.5 else 0.0
        rvol = float(f.get("1d_rvol_20d", 1.0))
        cmf = float(f.get("1d_cmf_20", 0.0))
        ema_stack = 1.0 if f.get("1d_ema_stack_aligned", 0.0) > 0.5 else 0.0
        ema_4h = 1.0 if f.get("4h_ema_stack_aligned", 0.0) > 0.5 else 0.0
        rsi = float(f.get("1d_rsi_14", 50.0))
        adx = float(f.get("1d_adx_14", 18.0))
        alpha_7 = float(f.get("1d_alpha_btc_7d", 0.0))
        oi_24h = float(f.get("oi_change_24h_pct", 0.0))
        funding = float(f.get("funding_rate_pct", 0.0))

        rsi_sweet = 1.0 if 52.0 <= rsi <= 68.0 else (-0.4 if rsi > 78.0 else 0.1)
        squeeze_term = max(0.0, (25.0 - bbw_rank) / 25.0) * 1.15 + squeeze * 0.65
        vol_term = np.tanh(max(0.0, rvol - 1.0) / 1.5) * 0.9 + np.clip(cmf * 2.5, -0.5, 0.8)
        trend_term = ema_stack * 0.85 + ema_4h * 0.35 + rsi_sweet * 0.5 + np.tanh(max(0.0, adx - 18.0) / 15.0) * 0.45
        deriv_term = np.tanh(max(0.0, oi_24h) / 20.0) * 0.65 + (0.45 if funding <= 0.0 else (-0.3 if funding > 0.03 else 0.1))
        alpha_term = np.tanh(alpha_7 / 12.0) * 0.7

        logit_7 = -1.35 + squeeze_term + vol_term + trend_term + deriv_term + alpha_term
        logit_15 = -1.65 + 0.9 * squeeze_term + 1.05 * vol_term + 1.1 * trend_term + 1.15 * deriv_term + alpha_term

        p7 = float(1.0 / (1.0 + np.exp(-logit_7)))
        p15 = float(1.0 / (1.0 + np.exp(-logit_15)))
        return round(float(np.clip(p7, 0.05, 0.95)), 4), round(
            float(np.clip(p15, 0.05, 0.95)), 4
        )

    def save(self) -> Path:
        self.model_dir.mkdir(parents=True, exist_ok=True)
        artifact = self.model_dir / "dual_horizon_tabular.pkl"
        with artifact.open("wb") as fp:
            pickle.dump(
                {
                    "feature_names": self.feature_names,
                    "models_7d": self.models_7d,
                    "models_15d": self.models_15d,
                },
                fp,
            )
        return artifact

    def load(self) -> bool:
        artifact = self.model_dir / "dual_horizon_tabular.pkl"
        if not artifact.exists():
            return False
        with artifact.open("rb") as fp:
            payload = pickle.load(fp)
        self.feature_names = payload["feature_names"]
        self.models_7d = payload["models_7d"]
        self.models_15d = payload["models_15d"]
        return True
