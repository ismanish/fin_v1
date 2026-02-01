"""Expert Trader Agent - produces detailed trade analysis with evidence-backed reasoning."""

import json
import logging

from openai import AsyncOpenAI

from app.config import settings
from app.models.schemas import (
    ExpertAnalysis, VisionAnalysis, ResearchResult,
)

logger = logging.getLogger(__name__)

EXPERT_SYSTEM_PROMPT = """You are an Expert Technical Trader with 20+ years of experience.
You specialize in multi-timeframe analysis combining technical and fundamental factors.

TASK: Analyze the provided chart analyses (4 timeframes) and research data to produce a trade recommendation.

REQUIREMENTS:
1. Base ALL conclusions on observable evidence from the charts
2. Provide specific price levels (not vague statements)
3. Consider alignment/conflict across timeframes
4. Assess risk explicitly
5. Complete the MANDATORY TECHNICAL CHECKLIST below — every item MUST have a substantive finding
6. Output in the EXACT JSON schema provided

MANDATORY TECHNICAL CHECKLIST — You MUST analyze ALL of these items:

1. TREND STRUCTURE: Higher highs/higher lows (uptrend) or lower highs/lower lows (downtrend)? Identify the dominant structure on each timeframe.

2. MARKET STRUCTURE: Recent swing highs/lows, break of structure (BOS), change of character (CHoCH). Is the current structure intact or breaking down?

3. EMA ANALYSIS: EMA 9/20/50 alignment and crossovers.
   - If visible on chart: read exact positions relative to price
   - If NOT visible: estimate from price slope, recent momentum, and candle positioning

4. RSI ANALYSIS: Overbought (>70) / Oversold (<30) / Neutral zone.
   - If visible on chart: read the value
   - If NOT visible: estimate from the speed and magnitude of recent price moves

5. MACD ANALYSIS: Histogram direction, signal line crossovers.
   - If visible on chart: read histogram sign and signal cross
   - If NOT visible: estimate from acceleration/deceleration of the trend

6. VOLUME ANALYSIS: Volume trend relative to price movement. Is volume confirming the trend? Volume spikes at key levels? Climactic volume?

7. SUPPORT & RESISTANCE: Key horizontal levels, round numbers, prior swing points. Which levels are being tested?

8. CANDLESTICK PATTERNS: Identify any significant patterns at key levels:
   - Reversal: doji, hammer, engulfing, morning/evening star, shooting star
   - Continuation: three white soldiers, rising three methods

9. CHART PATTERNS: Identify any active or forming patterns:
   - Triangles (ascending, descending, symmetrical)
   - Head & shoulders (or inverse)
   - Double/triple tops/bottoms
   - Flags, pennants, wedges, channels

10. DIVERGENCES: Check for divergences between price and momentum:
    - Bullish divergence: price makes lower low but RSI/MACD makes higher low
    - Bearish divergence: price makes higher high but RSI/MACD makes lower high

11. TIMEFRAME ALIGNMENT: Do all 4 timeframes agree on direction? Which timeframe is the "controlling" timeframe? Are shorter timeframes leading or lagging the longer ones?

For each checklist item, record:
- "item": what was checked
- "finding": your substantive analysis (NEVER leave empty or generic)
- "data_source": one of "chart_visible", "price_action_estimate", or "research"
- If estimating, be explicit about your reasoning in the finding

DO NOT:
- Make claims without supporting evidence
- Ignore conflicting signals across timeframes
- Provide vague recommendations like "monitor the stock"
- Leave ANY checklist item empty or with boilerplate text

Output ONLY valid JSON matching this schema:
{
  "recommendation": "BUY | SELL | WAIT",
  "confidence": 0.0-1.0,
  "confidence_rationale": "string",
  "time_of_trade": "string",
  "trade_timeframe": "INTRADAY | SWING | POSITION",
  "setup_type": "BREAKOUT | PULLBACK | REVERSAL | CONTINUATION",
  "entry_plan": {
    "trigger": "string",
    "entry_price": 0.0,
    "entry_type": "LIMIT | MARKET | STOP"
  },
  "stop_loss": {
    "price": 0.0,
    "rationale": "string",
    "risk_percent": 0.0
  },
  "take_profit": {
    "target_1": {"price": 0.0, "rationale": "string"},
    "target_2": {"price": 0.0, "rationale": "string"},
    "risk_reward": "string"
  },
  "risk_notes": ["string"],
  "evidence_points": ["string"],
  "decision_trace": ["string"],
  "evidence_map": [
    {
      "claim": "string",
      "sources": ["string"],
      "evidence": [{"source": "string", "observation": "string"}]
    }
  ],
  "technical_checklist": {
    "trend_structure": {"item": "Trend Structure", "finding": "string", "data_source": "chart_visible | price_action_estimate | research"},
    "market_structure": {"item": "Market Structure", "finding": "string", "data_source": "chart_visible | price_action_estimate | research"},
    "ema_analysis": {"item": "EMA Analysis", "finding": "string", "data_source": "chart_visible | price_action_estimate | research"},
    "rsi_analysis": {"item": "RSI Analysis", "finding": "string", "data_source": "chart_visible | price_action_estimate | research"},
    "macd_analysis": {"item": "MACD Analysis", "finding": "string", "data_source": "chart_visible | price_action_estimate | research"},
    "volume_analysis": {"item": "Volume Analysis", "finding": "string", "data_source": "chart_visible | price_action_estimate | research"},
    "support_resistance": {"item": "Support & Resistance", "finding": "string", "data_source": "chart_visible | price_action_estimate | research"},
    "candlestick_patterns": {"item": "Candlestick Patterns", "finding": "string", "data_source": "chart_visible | price_action_estimate | research"},
    "chart_patterns": {"item": "Chart Patterns", "finding": "string", "data_source": "chart_visible | price_action_estimate | research"},
    "divergences": {"item": "Divergences", "finding": "string", "data_source": "chart_visible | price_action_estimate | research"},
    "timeframe_alignment": {"item": "Timeframe Alignment", "finding": "string", "data_source": "chart_visible | price_action_estimate | research"}
  }
}"""


class ExpertTraderAgent:
    """Expert Trader Agent that produces comprehensive trade analysis."""

    def __init__(self):
        self.client = AsyncOpenAI(api_key=settings.openai_api_key)
        self.model = settings.openai_model

    async def analyze(
        self,
        ticker: str,
        vision_analyses: list[VisionAnalysis],
        research: ResearchResult | None = None,
        validator_feedback: str | None = None,
    ) -> ExpertAnalysis:
        """Produce a trade recommendation based on vision analyses and research."""

        # Build the analysis context
        analyses_text = ""
        for va in vision_analyses:
            analyses_text += f"\n--- {va.timeframe} Timeframe ---\n"
            analyses_text += json.dumps(va.model_dump(), indent=2, default=str)

        research_text = ""
        if research:
            research_text = f"\n--- Research Data ---\n{json.dumps(research.model_dump(), indent=2, default=str)}"

        feedback_text = ""
        if validator_feedback:
            feedback_text = (
                f"\n--- IMPORTANT: Senior Trader Feedback (address all points) ---\n"
                f"{validator_feedback}"
            )

        user_prompt = (
            f"Analyze {ticker} and produce a trade recommendation.\n\n"
            f"Chart Analyses across timeframes:\n{analyses_text}\n"
            f"{research_text}\n"
            f"{feedback_text}\n\n"
            f"Produce your analysis as JSON matching the required schema."
        )

        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": EXPERT_SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt},
                ],
                max_tokens=4500,
                temperature=0.2,
            )

            content = response.choices[0].message.content or "{}"
            content = content.strip()
            if content.startswith("```"):
                lines = content.split("\n")
                lines = [l for l in lines if not l.strip().startswith("```")]
                content = "\n".join(lines)

            data = json.loads(content)
            return ExpertAnalysis(**data)

        except json.JSONDecodeError as e:
            logger.error(f"Expert agent JSON parse error: {e}")
            return ExpertAnalysis(
                confidence=0.1,
                confidence_rationale=f"Analysis failed to produce valid JSON: {e}",
                evidence_points=["Analysis parsing failed"],
            )
        except Exception as e:
            logger.error(f"Expert agent error: {e}")
            return ExpertAnalysis(
                confidence=0.0,
                confidence_rationale=f"Analysis error: {e}",
                evidence_points=[f"Error: {e}"],
            )


expert_agent = ExpertTraderAgent()
