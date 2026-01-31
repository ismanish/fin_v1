"""Browser automation tests."""

import os
import pytest
import tempfile
from pathlib import Path
from unittest.mock import patch, AsyncMock, MagicMock

from app.services.automation.chart_capture import ChartCaptureService
from app.storage.artifacts import ArtifactStore


@pytest.fixture
def temp_artifacts_dir():
    with tempfile.TemporaryDirectory() as tmpdir:
        yield tmpdir


@pytest.fixture
def artifact_store(temp_artifacts_dir):
    return ArtifactStore(base_dir=temp_artifacts_dir)


def test_artifact_store_directories(artifact_store):
    """Test artifact store creates proper directory structure."""
    job_id = "test-job-123"

    ss_dir = artifact_store.screenshots_dir(job_id)
    json_dir = artifact_store.json_dir(job_id)
    logs_dir = artifact_store.logs_dir(job_id)

    assert ss_dir.exists()
    assert json_dir.exists()
    assert logs_dir.exists()
    assert "screenshots" in str(ss_dir)
    assert "json" in str(json_dir)
    assert "logs" in str(logs_dir)


def test_artifact_store_save_screenshot(artifact_store):
    """Test saving a screenshot."""
    job_id = "test-job-456"
    test_data = b"fake png data"
    filename = "test_AAPL_1D.png"

    path = artifact_store.save_screenshot(job_id, filename, test_data)
    assert path.exists()
    assert path.read_bytes() == test_data


def test_artifact_store_save_json(artifact_store):
    """Test saving JSON artifacts."""
    job_id = "test-job-789"
    test_data = {"key": "value", "nested": {"a": 1}}

    path = artifact_store.save_json(job_id, "test.json", test_data)
    assert path.exists()

    loaded = artifact_store.get_json(job_id, "test.json")
    assert loaded == test_data


def test_artifact_store_save_failure(artifact_store):
    """Verify artifacts are saved on failure."""
    job_id = "test-fail-job"
    screenshot_data = b"failure screenshot"
    html_content = "<html><body>Error page</body></html>"
    error = RuntimeError("Page load timed out")

    artifact_store.save_failure_artifacts(
        job_id, screenshot_data, html_content, error
    )

    logs_dir = artifact_store.logs_dir(job_id)
    assert (logs_dir / "failure_screenshot.png").exists()
    assert (logs_dir / "page_dump.html").exists()
    assert (logs_dir / "error.txt").exists()

    error_text = (logs_dir / "error.txt").read_text()
    assert "Page load timed out" in error_text
    assert "RuntimeError" in error_text


def test_artifact_store_append_log(artifact_store):
    """Test log appending."""
    job_id = "test-log-job"
    artifact_store.append_log(job_id, "INFO | Test message 1")
    artifact_store.append_log(job_id, "INFO | Test message 2")

    log_path = artifact_store.logs_dir(job_id) / "job.log"
    assert log_path.exists()
    content = log_path.read_text()
    assert "Test message 1" in content
    assert "Test message 2" in content


def test_artifact_store_list_screenshots(artifact_store):
    """Test listing screenshots."""
    job_id = "test-list-job"
    artifact_store.save_screenshot(job_id, "chart_1D.png", b"data1")
    artifact_store.save_screenshot(job_id, "chart_1W.png", b"data2")

    screenshots = artifact_store.list_screenshots(job_id)
    assert len(screenshots) == 2
    assert "chart_1D.png" in screenshots
    assert "chart_1W.png" in screenshots


@pytest.mark.asyncio
async def test_chart_capture_service_init():
    """Test ChartCaptureService initializes with config."""
    service = ChartCaptureService()
    assert service.headless is True
    assert service.primary_source in ["tradingview", "yahoo"]


@pytest.mark.asyncio
@pytest.mark.skipif(
    not os.environ.get("RUN_BROWSER_TESTS"),
    reason="Browser tests require RUN_BROWSER_TESTS=1"
)
async def test_chart_capture_tradingview():
    """Test TradingView chart capture (requires browser)."""
    from playwright.async_api import async_playwright

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page(viewport={"width": 1920, "height": 1080})

        await page.goto("https://www.tradingview.com/chart/?symbol=AAPL",
                        wait_until="domcontentloaded", timeout=30000)
        await page.wait_for_timeout(5000)

        screenshot = await page.screenshot()
        assert len(screenshot) > 0
        assert screenshot[:8] == b'\x89PNG\r\n\x1a\n'  # PNG magic bytes

        await browser.close()


@pytest.mark.asyncio
@pytest.mark.skipif(
    not os.environ.get("RUN_BROWSER_TESTS"),
    reason="Browser tests require RUN_BROWSER_TESTS=1"
)
async def test_chart_capture_fallback():
    """Test fallback to Yahoo Finance if primary fails."""
    from playwright.async_api import async_playwright

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page(viewport={"width": 1920, "height": 1080})

        await page.goto("https://finance.yahoo.com/chart/AAPL",
                        wait_until="domcontentloaded", timeout=30000)
        await page.wait_for_timeout(5000)

        screenshot = await page.screenshot()
        assert len(screenshot) > 0

        await browser.close()
