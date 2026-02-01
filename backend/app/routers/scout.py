"""API routes for the stock scouting pipeline."""

import asyncio
import logging
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import APIRouter, BackgroundTasks, HTTPException, Query

from app.config import settings
from app.models.schemas import (
    JobStatus, JobStatusResponse, ProgressInfo, ScoutResult,
    Recommendation, VisionAnalysis,
)
from app.services.automation.chart_capture import chart_capture_service
from app.services.automation.chart_generator import chart_generator_service
from app.services.vision.analyzer import vision_analyzer
from app.services.research.searcher import research_service
from app.services.agents.orchestrator import orchestrator
from app.storage.artifacts import artifact_store
from app.utils.helpers import utc_now

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["scout"])

# In-memory job store (for simplicity; use Redis/DB for production)
jobs: dict[str, dict[str, Any]] = {}

PIPELINE_STEPS = [
    "chart_capture",
    "vision_analysis",
    "research",
    "expert_analysis",
    "validation",
]


def _update_job(job_id: str, **kwargs):
    """Update job state."""
    if job_id in jobs:
        jobs[job_id].update(kwargs)
        jobs[job_id]["updated_at"] = utc_now()


def _add_log(job_id: str, message: str):
    """Add a log message to the job."""
    if job_id in jobs:
        jobs[job_id].setdefault("logs", []).append(message)
        artifact_store.append_log(job_id, message)


def _set_step(job_id: str, step: str, completed_steps: list[str]):
    """Update the current pipeline step."""
    remaining = [s for s in PIPELINE_STEPS if s not in completed_steps and s != step]
    percent = int((len(completed_steps) / len(PIPELINE_STEPS)) * 100)
    _update_job(
        job_id,
        current_step=step,
        steps_completed=completed_steps,
        steps_remaining=remaining,
        percent=percent,
    )


async def run_scout_pipeline(job_id: str, ticker: str, include_research: bool):
    """Execute the full scouting pipeline as a background task."""
    ticker = ticker.upper().strip()
    completed_steps = []

    try:
        _update_job(job_id, status=JobStatus.RUNNING)
        _add_log(job_id, f"INFO | Job started for ticker: {ticker}")

        # Step 1: Chart Capture (primary) with API-generated chart fallback
        _set_step(job_id, "chart_capture", completed_steps)
        _add_log(job_id, "INFO | Starting chart capture...")

        try:
            screenshots = await chart_capture_service.capture_all_timeframes(
                job_id, ticker
            )
            _add_log(
                job_id,
                f"INFO | Captured {len(screenshots)} charts via browser",
            )
        except Exception as e:
            _add_log(
                job_id,
                f"WARN | Browser capture failed ({e}), falling back to API chart generation...",
            )
            screenshots = await chart_generator_service.generate_all_timeframes(
                job_id, ticker
            )

        if not screenshots:
            raise RuntimeError("No charts were captured or generated")

        completed_steps.append("chart_capture")
        _add_log(job_id, f"INFO | Captured {len(screenshots)} charts")
        _set_step(job_id, "vision_analysis", completed_steps)

        # Step 2: Vision Analysis
        _add_log(job_id, "INFO | Starting vision analysis...")
        vision_analyses = await vision_analyzer.analyze_all_timeframes(
            screenshots, ticker
        )

        # Save vision analyses
        for va in vision_analyses:
            artifact_store.save_json(
                job_id,
                f"vision_{va.timeframe}.json",
                va.model_dump(),
            )

        completed_steps.append("vision_analysis")
        _add_log(job_id, "INFO | Vision analysis complete for all timeframes")
        _set_step(job_id, "research", completed_steps)

        # Step 3: Research (optional)
        research_result = None
        if include_research and settings.enable_research:
            _add_log(job_id, "INFO | Starting web research...")
            # Resolve company name and pass it to the research service
            company_name = await research_service.resolve_company_name(ticker)
            _add_log(job_id, f"INFO | Resolved ticker to: {company_name or ticker}")
            research_result = await research_service.research_ticker(ticker, company_name)
            artifact_store.save_json(
                job_id, "research.json", research_result.model_dump()
            )
            _add_log(job_id, "INFO | Research complete")
        else:
            _add_log(job_id, "INFO | Research skipped (disabled)")

        completed_steps.append("research")
        _set_step(job_id, "expert_analysis", completed_steps)

        # Step 4 & 5: Agent Pipeline (Expert + Validator with revision loop)
        _add_log(job_id, "INFO | Starting multi-agent analysis pipeline...")

        expert_analysis, validator_review, revision_history = (
            await orchestrator.run_analysis_pipeline(
                job_id=job_id,
                ticker=ticker,
                vision_analyses=vision_analyses,
                research=research_result,
            )
        )

        completed_steps.append("expert_analysis")
        completed_steps.append("validation")
        _set_step(job_id, "completed", completed_steps)

        # Determine final recommendation
        final_confidence = expert_analysis.confidence
        if validator_review.confidence_adjustment.adjusted > 0:
            final_confidence = validator_review.confidence_adjustment.adjusted

        # Build screenshot URLs
        screenshot_urls = {}
        for tf, path in screenshots.items():
            screenshot_urls[tf] = f"/api/artifacts/{job_id}/screenshots/{path.name}"

        # Build result
        result = ScoutResult(
            job_id=job_id,
            ticker=ticker,
            status=JobStatus.COMPLETED,
            screenshots=screenshot_urls,
            vision_analyses=vision_analyses,
            research=research_result,
            expert_analysis=expert_analysis,
            validator_review=validator_review,
            revision_history=revision_history,
            final_recommendation=expert_analysis.recommendation,
            final_confidence=final_confidence,
            chart_source=settings.chart_source,
            created_at=jobs[job_id]["created_at"],
            completed_at=utc_now(),
        )

        # Save final result
        artifact_store.save_json(job_id, "final_result.json", result.model_dump())

        _update_job(
            job_id,
            status=JobStatus.COMPLETED,
            result=result.model_dump(),
            percent=100,
        )
        _add_log(job_id, "INFO | Job completed successfully")

    except Exception as e:
        logger.exception(f"Pipeline failed for job {job_id}: {e}")
        _update_job(job_id, status=JobStatus.FAILED, error=str(e))
        _add_log(job_id, f"ERROR | Pipeline failed: {e}")

        # Save failure artifacts
        artifact_store.save_log(
            job_id, "pipeline_error.txt",
            f"{utc_now()}\n{type(e).__name__}: {e}"
        )


@router.post("/scout")
async def start_scout(
    background_tasks: BackgroundTasks,
    ticker: str = Query(..., description="Stock ticker symbol"),
    include_research: bool = Query(True, description="Include web research"),
) -> dict:
    """Start a new scouting job for a ticker."""
    ticker = ticker.upper().strip()
    if not ticker or len(ticker) > 10:
        raise HTTPException(status_code=400, detail="Invalid ticker symbol")

    job_id = str(uuid.uuid4())
    now = utc_now()

    jobs[job_id] = {
        "job_id": job_id,
        "ticker": ticker,
        "status": JobStatus.QUEUED,
        "current_step": "",
        "steps_completed": [],
        "steps_remaining": PIPELINE_STEPS.copy(),
        "percent": 0,
        "logs": [],
        "created_at": now,
        "updated_at": now,
        "result": None,
        "error": None,
    }

    background_tasks.add_task(run_scout_pipeline, job_id, ticker, include_research)

    return {"job_id": job_id, "status": "queued", "ticker": ticker}


@router.get("/status/{job_id}")
async def get_status(job_id: str) -> JobStatusResponse:
    """Get job progress and status."""
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail="Job not found")

    job = jobs[job_id]

    return JobStatusResponse(
        job_id=job_id,
        status=job["status"],
        ticker=job.get("ticker", ""),
        progress=ProgressInfo(
            current_step=job.get("current_step", ""),
            steps_completed=job.get("steps_completed", []),
            steps_remaining=job.get("steps_remaining", []),
            percent=job.get("percent", 0),
        ),
        logs=job.get("logs", [])[-50:],  # Last 50 log entries
        created_at=job.get("created_at", ""),
        updated_at=job.get("updated_at", ""),
    )


@router.get("/result/{job_id}")
async def get_result(job_id: str) -> dict:
    """Get final result (only available when status=completed)."""
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail="Job not found")

    job = jobs[job_id]

    if job["status"] == JobStatus.FAILED:
        raise HTTPException(
            status_code=500,
            detail=f"Job failed: {job.get('error', 'Unknown error')}",
        )

    if job["status"] != JobStatus.COMPLETED:
        raise HTTPException(
            status_code=202,
            detail=f"Job still in progress: {job['status'].value}",
        )

    return job.get("result", {})


@router.get("/jobs")
async def list_jobs() -> list[dict]:
    """List all jobs (most recent first)."""
    job_list = []
    for jid, job in sorted(
        jobs.items(), key=lambda x: x[1].get("created_at", ""), reverse=True
    ):
        job_list.append({
            "job_id": jid,
            "ticker": job.get("ticker", ""),
            "status": job["status"].value if isinstance(job["status"], JobStatus) else job["status"],
            "percent": job.get("percent", 0),
            "created_at": job.get("created_at", ""),
        })
    return job_list


@router.get("/health")
async def health_check() -> dict:
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": utc_now(),
        "chart_source": settings.chart_source,
        "research_enabled": settings.enable_research,
    }
