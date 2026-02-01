"""GPT-4o Vision analysis of chart screenshots."""

import base64
import json
import logging
from pathlib import Path

from openai import AsyncOpenAI

from app.config import settings
from app.models.schemas import VisionAnalysis
from app.utils.helpers import utc_now

logger = logging.getLogger(__name__)

VISION_SYSTEM_PROMPT = """You are an expert technical chart analyst. Analyze the provided stock chart screenshot and extract structured technical analysis data.

You must output ONLY valid JSON matching this exact schema:
{
  "timeframe": "<timeframe label>",
  "timestamp": "<ISO timestamp>",
  "indicators_visible": true | false,
  "trend": {
    "direction": "BULLISH | BEARISH | SIDEWAYS",
    "structure": "description of price structure",
    "strength": "STRONG | MODERATE | WEAK"
  },
  "key_levels": {
    "support": [list of support price levels as floats],
    "resistance": [list of resistance price levels as floats]
  },
  "indicators": {
    "ema_alignment": "BULLISH | BEARISH | MIXED",
    "ema_9": "above | below price",
    "ema_20": "above | below price",
    "ema_50": "above | below price",
    "rsi": {
      "value": <estimated RSI number>,
      "condition": "NEUTRAL | OVERBOUGHT | OVERSOLD",
      "divergence": "NONE | BULLISH | BEARISH"
    },
    "macd": {
      "histogram": "POSITIVE | NEGATIVE",
      "signal_cross": "BULLISH | BEARISH | NONE",
      "divergence": "NONE | BULLISH | BEARISH"
    },
    "volume": "ABOVE_AVERAGE | BELOW_AVERAGE | AVERAGE"
  },
  "patterns": ["list of chart patterns observed"],
  "observations": ["list of key observations about the chart"],
  "confidence": <0.0 to 1.0>
}

IMPORTANT:
- First determine whether technical indicators (EMA lines, RSI sub-panel, MACD sub-panel) are actually visible on the chart. Set "indicators_visible" accordingly.
- If indicators ARE visible: read exact values from the chart (EMA positions, RSI number, MACD histogram direction).
- If indicators are NOT visible: analyze the price action, candlestick structure, and volume bars to ESTIMATE trend direction, momentum, and likely indicator states. Clearly note in "observations" that values are estimated from price action.
- Be specific about price levels where possible
- Output ONLY the JSON object, no other text"""


class VisionAnalyzer:
    """Analyzes chart screenshots using GPT-4o vision."""

    def __init__(self):
        self.client = AsyncOpenAI(api_key=settings.openai_api_key)
        self.model = settings.openai_model

    async def analyze_screenshot(
        self, screenshot_path: Path, ticker: str, timeframe: str
    ) -> VisionAnalysis:
        """Analyze a single chart screenshot and return structured analysis."""
        image_data = screenshot_path.read_bytes()
        base64_image = base64.b64encode(image_data).decode("utf-8")

        # Determine image format
        suffix = screenshot_path.suffix.lower()
        media_type = "image/png" if suffix == ".png" else "image/jpeg"

        user_prompt = (
            f"Analyze this {ticker} stock chart for the {timeframe} timeframe. "
            f"Extract all visible technical analysis data including trend, "
            f"support/resistance levels, indicator readings (EMAs, RSI, MACD), "
            f"volume analysis, and chart patterns."
        )

        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": VISION_SYSTEM_PROMPT},
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": user_prompt},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:{media_type};base64,{base64_image}",
                                    "detail": "high",
                                },
                            },
                        ],
                    },
                ],
                max_tokens=2000,
                temperature=0.1,
            )

            content = response.choices[0].message.content or "{}"
            # Clean up response - extract JSON if wrapped in markdown
            content = content.strip()
            if content.startswith("```"):
                lines = content.split("\n")
                # Remove first and last lines (``` markers)
                lines = [l for l in lines if not l.strip().startswith("```")]
                content = "\n".join(lines)

            data = json.loads(content)
            data["timeframe"] = timeframe
            data["timestamp"] = data.get("timestamp", utc_now())

            return VisionAnalysis(**data)

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse vision response as JSON: {e}")
            return VisionAnalysis(
                timeframe=timeframe,
                timestamp=utc_now(),
                observations=[f"Vision analysis failed to produce valid JSON: {e}"],
                confidence=0.1,
            )
        except Exception as e:
            logger.error(f"Vision analysis failed for {ticker} {timeframe}: {e}")
            return VisionAnalysis(
                timeframe=timeframe,
                timestamp=utc_now(),
                observations=[f"Vision analysis error: {e}"],
                confidence=0.0,
            )

    async def analyze_all_timeframes(
        self, screenshots: dict[str, Path], ticker: str
    ) -> list[VisionAnalysis]:
        """Analyze all timeframe screenshots."""
        analyses = []
        for timeframe, path in screenshots.items():
            logger.info(f"Analyzing {ticker} {timeframe} chart...")
            analysis = await self.analyze_screenshot(path, ticker, timeframe)
            analyses.append(analysis)
        return analyses


vision_analyzer = VisionAnalyzer()
