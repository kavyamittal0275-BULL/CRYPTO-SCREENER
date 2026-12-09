"""Position sizing and risk management engine (1-2% account risk per trade)."""

from app.models.schemas import RiskCalculationRequest, RiskCalculationResponse


def calculate_position_risk(req: RiskCalculationRequest) -> RiskCalculationResponse:
    """
    Compute exact unit sizing, notional exposure, margin, and R:R for a trade
    constrained to `risk_per_trade_pct` (typically 1.0%-2.0%) of account equity.
    """
    risk_amount = req.account_equity_usd * (req.risk_per_trade_pct / 100.0)
    stop_distance = abs(req.entry_price - req.stop_loss_price)

    if stop_distance <= 0:
        raise ValueError("Stop-loss price must differ from entry price.")

    stop_distance_pct = (stop_distance / req.entry_price) * 100.0
    position_units = risk_amount / stop_distance
    position_notional = position_units * req.entry_price
    required_margin = position_notional / req.leverage

    reward_distance = abs(req.take_profit_price - req.entry_price)
    rr_ratio = reward_distance / stop_distance
    projected_profit = position_units * reward_distance

    # Approximate isolated liquidation distance (roughly 100% / leverage)
    approx_liq_pct = (100.0 / req.leverage) * 0.9
    liquidation_warning = req.leverage > 1.0 and stop_distance_pct >= approx_liq_pct

    return RiskCalculationResponse(
        risk_amount_usd=round(risk_amount, 2),
        stop_distance_pct=round(stop_distance_pct, 2),
        position_size_units=round(position_units, 6),
        position_notional_usd=round(position_notional, 2),
        required_margin_usd=round(required_margin, 2),
        reward_risk_ratio=round(rr_ratio, 2),
        projected_profit_usd=round(projected_profit, 2),
        liquidation_warning=liquidation_warning,
    )
