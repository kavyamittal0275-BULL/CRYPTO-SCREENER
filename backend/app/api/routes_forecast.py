"""Forecasting & Risk Management endpoints."""

from fastapi import APIRouter, HTTPException

from app.models.schemas import RiskCalculationRequest, RiskCalculationResponse
from app.services.risk_engine import calculate_position_risk

router = APIRouter(prefix="/api/v1/risk", tags=["Risk Management"])


@router.post("/calculate", response_model=RiskCalculationResponse)
async def compute_risk_sizing(payload: RiskCalculationRequest) -> RiskCalculationResponse:
    """Compute exact position size, notional exposure, margin, and R:R for 1-2% risk limits."""
    try:
        return calculate_position_risk(payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
