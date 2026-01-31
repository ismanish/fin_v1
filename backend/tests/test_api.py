"""API integration tests."""

import pytest
from unittest.mock import patch, AsyncMock
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app
from app.models.schemas import (
    VisionAnalysis, ExpertAnalysis, ValidatorReview, ResearchResult,
    Recommendation, ValidationStatus, JobStatus,
)


@pytest.fixture
def client():
    return TestClient(app)


def test_health_endpoint(client):
    """Test health check endpoint."""
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "timestamp" in data
    assert "chart_source" in data


def test_scout_endpoint_starts_job(client):
    """Test that POST /api/scout creates a job."""
    with patch("app.routers.scout.run_scout_pipeline"):
        response = client.post("/api/scout?ticker=AAPL")
        assert response.status_code == 200
        data = response.json()
        assert "job_id" in data
        assert data["status"] == "queued"
        assert data["ticker"] == "AAPL"


def test_scout_endpoint_invalid_ticker(client):
    """Test invalid ticker is rejected."""
    response = client.post("/api/scout?ticker=")
    assert response.status_code == 422 or response.status_code == 400


def test_status_endpoint_not_found(client):
    """Test status for non-existent job."""
    response = client.get("/api/status/non-existent-job-id")
    assert response.status_code == 404


def test_result_endpoint_not_found(client):
    """Test result for non-existent job."""
    response = client.get("/api/result/non-existent-job-id")
    assert response.status_code == 404


def test_status_endpoint_returns_progress(client):
    """Test status endpoint returns proper progress info."""
    # First create a job
    with patch("app.routers.scout.run_scout_pipeline"):
        response = client.post("/api/scout?ticker=NVDA")
        job_id = response.json()["job_id"]

    # Check status
    response = client.get(f"/api/status/{job_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["job_id"] == job_id
    assert data["ticker"] == "NVDA"
    assert data["status"] in ["queued", "running", "completed", "failed"]
    assert "progress" in data
    assert "percent" in data["progress"]


def test_jobs_list_endpoint(client):
    """Test listing all jobs."""
    with patch("app.routers.scout.run_scout_pipeline"):
        client.post("/api/scout?ticker=AAPL")
        client.post("/api/scout?ticker=NVDA")

    response = client.get("/api/jobs")
    assert response.status_code == 200
    jobs = response.json()
    assert isinstance(jobs, list)
    # Should have at least 2 jobs
    tickers = [j["ticker"] for j in jobs]
    assert "AAPL" in tickers
    assert "NVDA" in tickers


def test_scout_with_research_param(client):
    """Test scout with include_research parameter."""
    with patch("app.routers.scout.run_scout_pipeline"):
        response = client.post("/api/scout?ticker=AAPL&include_research=false")
        assert response.status_code == 200
        data = response.json()
        assert data["ticker"] == "AAPL"
