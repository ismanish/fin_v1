"""Senior Trader Validation Agent - reviews and validates expert analysis."""

import json
import logging

from openai import AsyncOpenAI

from app.config import settings
from app.models.schemas import (
    ValidatorReview, ExpertAnalysis, VisionAnalysis,
)

logger = logging.getLogger(__name__)

VALIDATOR_SYSTEM_PROMPT = """You are a Senior Trader and Risk Manager with 30+ years of experience.
You have survived multiple market cycles, crashes, and black swan events.

TASK: Validate the Expert Trader's analysis and recommendation.

REVIEW CRITERIA:
1. Logical Consistency: Does evidence support conclusions?
2. Risk Assessment: Is stop loss appropriate? Position sizing mentioned?
3. Timeframe Alignment: Do timeframes agree or conflict?
4. Missing Signals: Did Expert miss important patterns or risks?
5. Bias Detection: Is there cherry-picking or confirmation bias?
6. Market Context: Is broader market considered?
7. Checklist Coverage: Did the Expert complete ALL 11 mandatory checklist items?
   - Every item must have a substantive finding (not empty or generic)
   - Items sourced from "price_action_estimate" should have clear reasoning
   - Flag any items the Expert skipped or filled with boilerplate

Output ONLY valid JSON matching this schema:
{
  "status": "APPROVE | REVISE",
  "validation_checks": {
    "logical_consistency": {"passed": true/false, "notes": "string"},
    "risk_assessment": {"passed": true/false, "notes": "string"},
    "timeframe_alignment": {"passed": true/false, "notes": "string"},
    "missed_signals": {"passed": true/false, "notes": "string"},
    "bias_detection": {"passed": true/false, "notes": "string"},
    "market_context": {"passed": true/false, "notes": "string"},
    "checklist_coverage": {"passed": true/false, "notes": "string"}
  },
  "issues_found": ["string"],
  "requested_changes": ["string"],
  "risk_flags": ["string"],
  "confidence_adjustment": {
    "original": 0.0,
    "adjusted": 0.0,
    "reason": "string"
  },
  "final_amendments": ["string"]
}"""


class ValidatorAgent:
    """Senior Trader Validation Agent that reviews expert analysis."""

    def __init__(self):
        self.client = AsyncOpenAI(api_key=settings.openai_api_key)
        self.model = settings.openai_model

    async def validate(
        self,
        ticker: str,
        expert_analysis: ExpertAnalysis,
        vision_analyses: list[VisionAnalysis],
        attempt: int = 1,
    ) -> ValidatorReview:
        """Review the expert's analysis for consistency and risk."""

        expert_text = json.dumps(expert_analysis.model_dump(), indent=2, default=str)

        vision_text = ""
        for va in vision_analyses:
            vision_text += f"\n--- {va.timeframe} ---\n"
            vision_text += json.dumps(va.model_dump(), indent=2, default=str)

        user_prompt = (
            f"Review this Expert Trader analysis for {ticker} (review attempt {attempt}).\n\n"
            f"Expert Analysis:\n{expert_text}\n\n"
            f"Original Chart Data:\n{vision_text}\n\n"
            f"Validate the analysis against the review criteria and produce your assessment.\n\n"
            f"Pay special attention to whether the Expert completed all 11 mandatory technical "
            f"checklist items with substantive findings. REVISE if any items are missing or "
            f"lack proper analysis."
        )

        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": VALIDATOR_SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt},
                ],
                max_tokens=2500,
                temperature=0.2,
            )

            content = response.choices[0].message.content or "{}"
            content = content.strip()
            if content.startswith("```"):
                lines = content.split("\n")
                lines = [l for l in lines if not l.strip().startswith("```")]
                content = "\n".join(lines)

            data = json.loads(content)

            # Map "pass" to "passed" if needed (JSON might use "pass")
            if "validation_checks" in data:
                for check_name, check_val in data["validation_checks"].items():
                    if isinstance(check_val, dict) and "pass" in check_val:
                        check_val["passed"] = check_val.pop("pass")

            return ValidatorReview(**data)

        except json.JSONDecodeError as e:
            logger.error(f"Validator JSON parse error: {e}")
            return ValidatorReview(
                status="APPROVE",
                issues_found=[f"Validation parsing failed: {e}"],
                final_amendments=["Unable to fully validate - proceed with caution"],
            )
        except Exception as e:
            logger.error(f"Validator error: {e}")
            return ValidatorReview(
                status="APPROVE",
                issues_found=[f"Validation error: {e}"],
                final_amendments=["Validation error occurred - proceed with caution"],
            )


validator_agent = ValidatorAgent()
