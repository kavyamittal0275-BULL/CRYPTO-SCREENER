"""PyTorch GRU + Temporal Attention Quantile Forecaster for 7D/15D P10/P50/P90 trajectories."""

from __future__ import annotations

from pathlib import Path
from typing import List, Tuple

import numpy as np
import torch
import torch.nn as nn


QUANTILES = (0.10, 0.50, 0.90)


class PinballLoss(nn.Module):
    """Multi-quantile pinball loss for calibrated P10 / P50 / P90 price trajectory cones."""

    def __init__(self, quantiles: Tuple[float, ...] = QUANTILES) -> None:
        super().__init__()
        self.quantiles = quantiles

    def forward(self, preds: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
        # preds: [B, H, Q], target: [B, H]
        losses = []
        for idx, q in enumerate(self.quantiles):
            err = target - preds[:, :, idx]
            losses.append(torch.maximum(q * err, (q - 1.0) * err))
        return torch.stack(losses, dim=-1).mean()


class TemporalQuantileTrajectoryNet(nn.Module):
    """
    Lightweight Temporal Fusion / Gated-Attention GRU architecture forecasting
    normalized forward log-return quantiles (P10, P50, P90) across 1..15 days.
    """

    def __init__(
        self,
        input_dim: int = 12,
        hidden_dim: int = 64,
        num_layers: int = 2,
        horizon_days: int = 15,
        dropout: float = 0.15,
    ) -> None:
        super().__init__()
        self.horizon_days = horizon_days
        self.encoder = nn.GRU(
            input_size=input_dim,
            hidden_size=hidden_dim,
            num_layers=num_layers,
            batch_first=True,
            dropout=dropout if num_layers > 1 else 0.0,
        )
        self.attn = nn.MultiheadAttention(
            embed_dim=hidden_dim, num_heads=4, dropout=dropout, batch_first=True
        )
        self.norm = nn.LayerNorm(hidden_dim)
        self.head = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim),
            nn.GELU(),
            nn.Linear(hidden_dim, horizon_days * len(QUANTILES)),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # x: [B, T, input_dim]
        seq_out, _ = self.encoder(x)
        attn_out, _ = self.attn(seq_out, seq_out, seq_out)
        ctx = self.norm(seq_out + attn_out)[:, -1, :]
        raw = self.head(ctx).view(-1, self.horizon_days, len(QUANTILES))
        # Enforce monotonic quantile ordering P10 <= P50 <= P90
        p10 = raw[:, :, 0]
        p50 = p10 + torch.nn.functional.softplus(raw[:, :, 1])
        p90 = p50 + torch.nn.functional.softplus(raw[:, :, 2])
        return torch.stack([p10, p50, p90], dim=-1)


class TrajectoryQuantileForecaster:
    """Wrapper managing PyTorch trajectory inference and volatility-calibrated fallback."""

    def __init__(self, model_dir: str | Path = "artifacts/models") -> None:
        self.model_dir = Path(model_dir)
        self.device = torch.device("cpu")
        self.net = TemporalQuantileTrajectoryNet()
        self.is_trained = False
        self._try_load()

    def _try_load(self) -> None:
        weights_path = self.model_dir / "temporal_quantile_net.pt"
        if weights_path.exists():
            state = torch.load(weights_path, map_location=self.device, weights_only=True)
            self.net.load_state_dict(state)
            self.net.eval()
            self.is_trained = True

    def forecast_price_cone(
        self,
        seq_features: Optional[np.ndarray],
        current_price: float,
        atr_pct_1d: float,
        prob_7d: float,
        prob_15d: float,
    ) -> List[Tuple[int, float, float, float]]:
        """
        Return 15 daily points `(day_offset, p10_price, p50_price, p90_price)`.
        Uses trained PyTorch TemporalQuantileTrajectoryNet when available, otherwise
        uses an ATR-diffusion + drift-adjusted quantile model anchored to ML probabilities.
        """
        if self.is_trained and seq_features is not None and seq_features.ndim == 2:
            with torch.no_grad():
                tensor_x = torch.tensor(seq_features, dtype=torch.float32).unsqueeze(0)
                q_returns = self.net(tensor_x).squeeze(0).numpy()  # [15, 3]
            cone: List[Tuple[int, float, float, float]] = []
            for d in range(15):
                r10, r50, r90 = q_returns[d]
                cone.append(
                    (
                        d + 1,
                        round(current_price * float(np.exp(r10)), 6),
                        round(current_price * float(np.exp(r50)), 6),
                        round(current_price * float(np.exp(r90)), 6),
                    )
                )
            return cone

        # Volatility-scaled stochastic cone calibrated to 1D ATR% and ML upside probabilities
        daily_sigma = max(atr_pct_1d / 100.0, 0.025) * 0.72
        drift_7d = (prob_7d - 0.38) * 0.24
        drift_15d = (prob_15d - 0.35) * 0.38

        cone = []
        for day in range(1, 16):
            # Piecewise smooth drift interpolation
            if day <= 7:
                mu = drift_7d * (day / 7.0)
            else:
                mu = drift_7d + (drift_15d - drift_7d) * ((day - 7) / 8.0)

            vol_t = daily_sigma * np.sqrt(day)
            p10 = current_price * np.exp(mu - 1.2816 * vol_t)
            p50 = current_price * np.exp(mu)
            p90 = current_price * np.exp(mu + 1.2816 * vol_t)
            cone.append((day, round(float(p10), 6), round(float(p50), 6), round(float(p90), 6)))
        return cone
