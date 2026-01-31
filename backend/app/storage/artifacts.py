import json
import logging
from datetime import datetime, timezone
from pathlib import Path

from app.config import settings

logger = logging.getLogger(__name__)


class ArtifactStore:
    """Manages artifact storage for scout jobs."""

    def __init__(self, base_dir: str | None = None):
        self.base_dir = Path(base_dir) if base_dir else settings.artifacts_path

    def job_dir(self, job_id: str) -> Path:
        return self.base_dir / job_id

    def screenshots_dir(self, job_id: str) -> Path:
        d = self.job_dir(job_id) / "screenshots"
        d.mkdir(parents=True, exist_ok=True)
        return d

    def json_dir(self, job_id: str) -> Path:
        d = self.job_dir(job_id) / "json"
        d.mkdir(parents=True, exist_ok=True)
        return d

    def logs_dir(self, job_id: str) -> Path:
        d = self.job_dir(job_id) / "logs"
        d.mkdir(parents=True, exist_ok=True)
        return d

    def save_screenshot(self, job_id: str, filename: str, data: bytes) -> Path:
        path = self.screenshots_dir(job_id) / filename
        path.write_bytes(data)
        logger.info(f"Screenshot saved: {path}")
        return path

    def save_json(self, job_id: str, filename: str, data: dict) -> Path:
        path = self.json_dir(job_id) / filename
        path.write_text(json.dumps(data, indent=2, default=str))
        logger.info(f"JSON saved: {path}")
        return path

    def save_log(self, job_id: str, filename: str, content: str) -> Path:
        path = self.logs_dir(job_id) / filename
        path.write_text(content)
        return path

    def append_log(self, job_id: str, message: str):
        path = self.logs_dir(job_id) / "job.log"
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        with open(path, "a") as f:
            f.write(f"{ts} | {message}\n")

    def get_screenshot_path(self, job_id: str, filename: str) -> Path:
        return self.screenshots_dir(job_id) / filename

    def get_json(self, job_id: str, filename: str) -> dict | None:
        path = self.json_dir(job_id) / filename
        if path.exists():
            return json.loads(path.read_text())
        return None

    def list_screenshots(self, job_id: str) -> list[str]:
        d = self.screenshots_dir(job_id)
        if d.exists():
            return [f.name for f in d.glob("*.png")]
        return []

    def save_failure_artifacts(
        self, job_id: str, screenshot_data: bytes | None,
        html_content: str | None, error: Exception
    ):
        logs_dir = self.logs_dir(job_id)
        if screenshot_data:
            (logs_dir / "failure_screenshot.png").write_bytes(screenshot_data)
        if html_content:
            (logs_dir / "page_dump.html").write_text(html_content)
        (logs_dir / "error.txt").write_text(
            f"{datetime.now(timezone.utc).isoformat()}\n{type(error).__name__}: {error}"
        )
        logger.error(f"Failure artifacts saved for job {job_id}: {error}")


artifact_store = ArtifactStore()
