"""Gemini AI structured trade thesis endpoint."""

from fastapi import APIRouter, Body
from pydantic import BaseModel

from app.llm.gemini_reasoner import GeminiThesisGenerator
from app.models.schemas import BreakoutCandidate, GeminiTradeThesis

router = APIRouter(prefix="/api/v1/thesis", tags=["Gemini Reasoning"])


class ThesisRequest(BaseModel):
    candidate: BreakoutCandidate
    market_regime_hint: str = "Volatility Compression"
    news_context: str = ""


@router.post("/generate", response_model=GeminiTradeThesis)
async def generate_trade_thesis(payload: ThesisRequest = Body(...)) -> GeminiTradeThesis:
    """Generate a structured JSON Gemini AI trade thesis for a breakout candidate."""
    generator = GeminiThesisGenerator()
    return await generator.generate_thesis(
        candidate=payload.candidate,
        market_regime_hint=payload.market_regime_hint,
        news_context=payload.news_context,
    )
