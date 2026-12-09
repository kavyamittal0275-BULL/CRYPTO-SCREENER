"""Gemini API structured JSON trade thesis generator."""

from __future__ import annotations

from datetime import datetime, timezone
import json
from typing import Optional

from google import genai
from google.genai import types
import structlog

from app.config import get_settings
from app.models.schemas import BreakoutCandidate, GeminiTradeThesis

logger = structlog.get_logger(__name__)


class GeminiThesisGenerator:
    """
    Synthesizes multi-timeframe quantitative features, derivatives positioning,
    and market regime context into structured JSON trade theses via the Gemini API.
    """

    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None) -> None:
        settings = get_settings()
        self.api_key = api_key if api_key is not None else settings.GEMINI_API_KEY
        self.model = model or settings.GEMINI_MODEL
        self._client = genai.Client(api_key=self.api_key) if self.api_key else None

    async def generate_thesis(
        self,
        candidate: BreakoutCandidate,
        market_regime_hint: str = "Volatility Compression",
        news_context: str = "",
    ) -> GeminiTradeThesis:
        """
        Call Gemini API with strict Pydantic JSON response schema.
        Falls back to a deterministic quantitative synthesis if GEMINI_API_KEY is unset.
        """
        if self._client is None:
            return self._deterministic_synthesis(candidate, market_regime_hint)

        tf_1d = candidate.timeframe_signals.get("1d")
        tf_4h = candidate.timeframe_signals.get("4h")

        prompt = (
            f"Analyze this quantitative cryptocurrency breakout candidate and output a structured "
            f"institutional trade thesis in JSON.\n\n"
            f"Asset: {candidate.symbol} ({candidate.exchange} {candidate.market_type})\n"
            f"Spot/Mark Price: ${candidate.price:.6g} | 24h Volume: ${candidate.volume_24h_usd:,.0f}\n"
            f"Confluence Score: {candidate.confluence_score}/100 "
            f"(ML={candidate.ml_component_score}, Tech={candidate.technical_component_score}, Deriv={candidate.derivatives_component_score})\n"
            f"7D Upside Prob (>=+12% before -6%): {candidate.forecast_7d.upside_probability:.1%} "
            f"| P50 Target: ${candidate.forecast_7d.p50_price:.6g}\n"
            f"15D Upside Prob (>=+25% before -10%): {candidate.forecast_15d.upside_probability:.1%} "
            f"| P50 Target: ${candidate.forecast_15d.p50_price:.6g}\n"
            f"Entry Zone: ${candidate.levels.entry_zone_low:.6g} - ${candidate.levels.entry_zone_high:.6g}\n"
            f"Stop Loss: ${candidate.levels.stop_loss:.6g} | TP7: ${candidate.levels.take_profit_7d:.6g} | TP15: ${candidate.levels.take_profit_15d:.6g}\n"
            f"Derivatives: OI 24h {candidate.derivatives.oi_change_24h_pct:+.1f}%, "
            f"OI 7D {candidate.derivatives.oi_change_7d_pct:+.1f}%, "
            f"Funding {candidate.derivatives.funding_rate_pct:+.4f}%\n"
            f"1D Signals: {tf_1d.model_dump() if tf_1d else {}}\n"
            f"4H Signals: {tf_4h.model_dump() if tf_4h else {}}\n"
            f"Catalysts: {candidate.catalysts}\n"
            f"Macro Regime Hint: {market_regime_hint}\n"
            f"News/Sentiment Context: {news_context or 'No breaking adverse news reported.'}\n"
        )

        try:
            response = await self._client.aio.models.generate_content(
                model=self.model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=GeminiTradeThesis,
                    temperature=0.25,
                ),
            )
            payload = json.loads(response.text)
            payload["symbol"] = candidate.symbol
            payload["generated_at"] = datetime.now(timezone.utc).isoformat()
            return GeminiTradeThesis.model_validate(payload)
        except Exception as exc:
            logger.warning("gemini_thesis_fallback", symbol=candidate.symbol, error=str(exc))
            return self._deterministic_synthesis(candidate, market_regime_hint)

    @staticmethod
    def _deterministic_synthesis(
        candidate: BreakoutCandidate, market_regime_hint: str
    ) -> GeminiTradeThesis:
        tf_1d = candidate.timeframe_signals.get("1d")
        tier = (
            "Tier-1 High Conviction"
            if candidate.confluence_score >= 76.0
            else ("Tier-2 Tactical" if candidate.confluence_score >= 62.0 else "Watchlist Only")
        )
        bbw_str = f"{tf_1d.bbw_percentile_90d:.1f}th pct" if tf_1d else "compressed"
        alpha_str = f"{tf_1d.alpha_btc_7d:+.1f}%" if tf_1d else "positive"

        regime_map = {
            "Risk-On Expansion",
            "Volatility Compression",
            "Rotation / Altseason",
            "Neutral Chop",
            "Risk-Off Deleveraging",
        }
        regime = market_regime_hint if market_regime_hint in regime_map else "Volatility Compression"

        summary = (
            f"{candidate.base_asset} prints a {candidate.confluence_score:.1f}/100 Confluence Score "
            f"driven by {bbw_str} 90-day Bollinger Band compression, {alpha_str} 7D beta-adjusted "
            f"alpha vs BTC, and {candidate.forecast_7d.upside_probability:.0%} 7D / "
            f"{candidate.forecast_15d.upside_probability:.0%} 15D first-passage breakout odds."
        )

        invalidation_risks = [
            f"Daily close below ATR invalidation at ${candidate.levels.stop_loss:,.4f} voids squeeze structure.",
            "Sudden BTC correlation spike or funding overheating above +0.04% per 8h.",
        ]
        if candidate.derivatives.oi_change_24h_pct > 25.0:
            invalidation_risks.append("Elevated 24h OI expansion increases two-way liquidation wick risk.")

        execution_plan = (
            f"Scale limit bids inside ${candidate.levels.entry_zone_low:,.4f}–"
            f"${candidate.levels.entry_zone_high:,.4f} with hard stop at "
            f"${candidate.levels.stop_loss:,.4f}. Trim 50% at 7D target "
            f"${candidate.levels.take_profit_7d:,.4f} ({candidate.levels.risk_reward_7d:.1f}R) "
            f"and trail remainder toward 15D target ${candidate.levels.take_profit_15d:,.4f}."
        )

        sentiment_score = int(min(96, max(45, round(candidate.confluence_score * 0.95 + 4))))

        return GeminiTradeThesis(
            symbol=candidate.symbol,
            market_regime=regime,  # type: ignore[arg-type]
            conviction_tier=tier,  # type: ignore[arg-type]
            executive_summary=summary,
            bull_case_catalysts=candidate.catalysts[:4],
            invalidation_risks=invalidation_risks,
            execution_plan=execution_plan,
            sentiment_alignment_score=sentiment_score,
            generated_at=datetime.now(timezone.utc),
        )
