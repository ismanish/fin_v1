"""FastAPI entry point for Stock Market Opportunity Scout."""

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from app.config import settings
from app.routers.scout import router as scout_router
from app.utils.helpers import setup_logging

setup_logging()
logger = logging.getLogger(__name__)

# Ensure artifacts directory exists
artifacts_dir = settings.artifacts_path
artifacts_dir.mkdir(parents=True, exist_ok=True)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Stock Market Opportunity Scout starting up...")
    logger.info(f"Chart source: {settings.chart_source}")
    logger.info(f"Fallback source: {settings.fallback_chart_source}")
    logger.info(f"Research enabled: {settings.enable_research}")
    logger.info(f"Max revision cycles: {settings.max_revision_cycles}")
    logger.info(f"Artifacts directory: {settings.artifacts_path.absolute()}")
    yield


app = FastAPI(
    title="Stock Market Opportunity Scout",
    description="Real-time stock scouting using browser automation and AI vision analysis",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routes
app.include_router(scout_router)


@app.get("/api/artifacts/{job_id}/screenshots/{filename}")
async def serve_screenshot(job_id: str, filename: str):
    """Serve screenshot files for the frontend."""
    file_path = artifacts_dir / job_id / "screenshots" / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Screenshot not found")
    return FileResponse(str(file_path), media_type="image/png")


@app.get("/api/artifacts/{job_id}/json/{filename}")
async def serve_json_artifact(job_id: str, filename: str):
    """Serve JSON artifact files."""
    file_path = artifacts_dir / job_id / "json" / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Artifact not found")
    return FileResponse(str(file_path), media_type="application/json")
