"""Orchestrates the multi-agent analysis pipeline."""

import json
import logging

from app.config import settings
from app.models.schemas import (
    ExpertAnalysis, ValidatorReview, VisionAnalysis,
    ResearchResult, ValidationStatus,
)
from app.services.agents.expert import expert_agent
from app.services.agents.validator import validator_agent
from app.storage.artifacts import artifact_store

logger = logging.getLogger(__name__)


class AgentOrchestrator:
    """Manages the Expert -> Validator feedback loop."""

    def __init__(self):
        self.max_cycles = settings.max_revision_cycles

    async def run_analysis_pipeline(
        self,
        job_id: str,
        ticker: str,
        vision_analyses: list[VisionAnalysis],
        research: ResearchResult | None = None,
    ) -> tuple[ExpertAnalysis, ValidatorReview, list[dict]]:
        """
        Run the full agent pipeline with revision loop.
        Returns: (final_expert_analysis, final_validator_review, revision_history)
        """
        revision_history = []
        validator_feedback = None

        for cycle in range(self.max_cycles + 1):
            cycle_num = cycle + 1
            logger.info(f"Agent cycle {cycle_num}/{self.max_cycles + 1} for {ticker}")
            artifact_store.append_log(
                job_id, f"INFO | Expert analysis started (cycle {cycle_num})"
            )

            # Expert analysis
            expert_analysis = await expert_agent.analyze(
                ticker=ticker,
                vision_analyses=vision_analyses,
                research=research,
                validator_feedback=validator_feedback,
            )

            # Save expert output
            artifact_store.save_json(
                job_id,
                f"expert_analysis_v{cycle_num}.json",
                expert_analysis.model_dump(),
            )
            artifact_store.append_log(
                job_id, f"INFO | Expert analysis complete (cycle {cycle_num})"
            )

            # Validator review
            artifact_store.append_log(
                job_id, f"INFO | Validator review started (cycle {cycle_num})"
            )
            validator_review = await validator_agent.validate(
                ticker=ticker,
                expert_analysis=expert_analysis,
                vision_analyses=vision_analyses,
                attempt=cycle_num,
            )

            # Save validator output
            artifact_store.save_json(
                job_id,
                f"validator_review_v{cycle_num}.json",
                validator_review.model_dump(),
            )

            # Record in history
            revision_history.append({
                "cycle": cycle_num,
                "expert_recommendation": expert_analysis.recommendation.value,
                "expert_confidence": expert_analysis.confidence,
                "validator_status": validator_review.status.value,
                "issues_found": validator_review.issues_found,
                "requested_changes": validator_review.requested_changes,
            })

            if validator_review.status == ValidationStatus.APPROVE:
                artifact_store.append_log(
                    job_id, f"INFO | Validator: APPROVED (cycle {cycle_num})"
                )
                return expert_analysis, validator_review, revision_history

            # REVISE - prepare feedback for next cycle
            if cycle < self.max_cycles:
                artifact_store.append_log(
                    job_id,
                    f"INFO | Validator: REVISE - {len(validator_review.requested_changes)} changes requested"
                )
                validator_feedback = json.dumps({
                    "issues": validator_review.issues_found,
                    "changes_requested": validator_review.requested_changes,
                    "risk_flags": validator_review.risk_flags,
                }, indent=2)
            else:
                # Max cycles reached
                artifact_store.append_log(
                    job_id,
                    "WARN | Max revision cycles reached - proceeding with disclaimer"
                )
                validator_review.final_amendments.append(
                    "WARNING: Maximum revision cycles reached. Validation incomplete."
                )
                return expert_analysis, validator_review, revision_history

        # Should not reach here, but just in case
        return expert_analysis, validator_review, revision_history


orchestrator = AgentOrchestrator()
