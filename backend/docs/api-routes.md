# API Routes Reference

> **File:** `app/routers/scout.py` (routes) + `app/main.py` (static file routes)
> **Purpose:** Defines all HTTP endpoints for the stock scouting pipeline — job creation, status polling, result retrieval, and artifact serving.
> **Dependencies:** `fastapi`, `app.config.settings`, `app.models.schemas`, all service modules, `app.storage.artifacts`, `app.utils.helpers`

---

## Global State

### `jobs: dict[str, dict[str, Any]]`
In-memory dictionary mapping job IDs to job state. Each entry tracks:

| Key | Type | Description |
|-----|------|-------------|
| `job_id` | `str` | UUID for the job |
| `ticker` | `str` | Stock ticker symbol |
| `status` | `JobStatus` | Current job status enum |
| `current_step` | `str` | Currently executing pipeline step |
| `steps_completed` | `list[str]` | List of completed step names |
| `steps_remaining` | `list[str]` | List of pending step names |
| `percent` | `int` | Progress percentage (0-100) |
| `logs` | `list[str]` | Log messages for the job |
| `created_at` | `str` | ISO timestamp of creation |
| `updated_at` | `str` | ISO timestamp of last update |
| `result` | `dict | None` | Serialized `ScoutResult` when complete |
| `error` | `str | None` | Error message if failed |

> **Note:** This is an in-memory store. All data is lost on server restart. For production, use Redis or a database.

### `PIPELINE_STEPS: list[str]`
```python
PIPELINE_STEPS = ["chart_capture", "vision_analysis", "research", "expert_analysis", "validation"]
```

---

## Helper Functions

### `_update_job(job_id: str, **kwargs) -> None`
Updates the in-memory job state with the provided key-value pairs and automatically sets `updated_at` to the current UTC timestamp.

### `_add_log(job_id: str, message: str) -> None`
Appends a log message to both the in-memory `logs` list and the on-disk job log via `artifact_store.append_log()`.

### `_set_step(job_id: str, step: str, completed_steps: list[str]) -> None`
Updates the current pipeline step, calculates remaining steps, computes the progress percentage, and calls `_update_job()`.

**Percentage formula:** `int((len(completed_steps) / len(PIPELINE_STEPS)) * 100)`

---

## Background Pipeline

### `run_scout_pipeline(job_id: str, ticker: str, include_research: bool) -> None`

Executes the full scouting pipeline as a FastAPI background task. This is an `async` function.

**Step-by-step flow:**

1. **Mark job as RUNNING** — Update status, add start log
2. **Step 1: Chart Capture**
   - Try `chart_capture_service.capture_all_timeframes(job_id, ticker)` (Playwright browser)
   - If browser capture fails, fall back to `chart_generator_service.generate_all_timeframes(job_id, ticker)` (API + mplfinance)
   - If no charts at all, raise `RuntimeError`
   - Result: `dict[str, Path]` mapping timeframe labels to screenshot paths
3. **Step 2: Vision Analysis**
   - Call `vision_analyzer.analyze_all_timeframes(screenshots, ticker)`
   - Save each `VisionAnalysis` as `vision_{timeframe}.json`
   - Result: `list[VisionAnalysis]`
4. **Step 3: Research (optional)**
   - Only runs if `include_research=True` AND `settings.enable_research=True`
   - Resolves company name via GPT-4o-mini, then searches via Tavily/SerpAPI
   - Saves `research.json`
   - Result: `ResearchResult | None`
5. **Steps 4 & 5: Agent Pipeline**
   - Call `orchestrator.run_analysis_pipeline(job_id, ticker, vision_analyses, research)`
   - This runs the Expert→Validator revision loop (up to `max_revision_cycles + 1` iterations)
   - Result: `(ExpertAnalysis, ValidatorReview, list[dict])`
6. **Build Result**
   - Determine `final_confidence` (validator-adjusted if available)
   - Build screenshot URLs: `/api/artifacts/{job_id}/screenshots/{filename}`
   - Construct `ScoutResult` and save as `final_result.json`
   - Mark job as COMPLETED

**Error handling:** Any exception causes the job to be marked as FAILED with the error message saved.

---

## Endpoints

### `POST /api/scout`

Start a new scouting job.

**Parameters:**

| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `ticker` | `str` (query, required) | — | Stock ticker symbol (max 10 chars) |
| `include_research` | `bool` (query) | `true` | Whether to include web research |

**Validation:** Rejects empty tickers or those longer than 10 characters (HTTP 400).

**Response (200):**
```json
{
  "job_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "status": "queued",
  "ticker": "AAPL"
}
```

**Example:**
```bash
curl -X POST "http://localhost:8000/api/scout?ticker=AAPL&include_research=true"
```

---

### `GET /api/status/{job_id}`

Get job progress and status. Used for polling during pipeline execution.

**Response (200) — JobStatusResponse:**
```json
{
  "job_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "status": "running",
  "ticker": "AAPL",
  "progress": {
    "current_step": "vision_analysis",
    "steps_completed": ["chart_capture"],
    "steps_remaining": ["research", "expert_analysis", "validation"],
    "percent": 20
  },
  "logs": [
    "INFO | Job started for ticker: AAPL",
    "INFO | Starting chart capture...",
    "INFO | Captured 4 charts via browser",
    "INFO | Starting vision analysis..."
  ],
  "created_at": "2025-01-15T14:30:00+00:00",
  "updated_at": "2025-01-15T14:31:15+00:00"
}
```

**Log limit:** Only the last 50 log entries are returned.

**Error (404):** Job not found.

**Example:**
```bash
curl "http://localhost:8000/api/status/a1b2c3d4-e5f6-7890-abcd-ef1234567890"
```

---

### `GET /api/result/{job_id}`

Get the final analysis result. Only available when `status=completed`.

**Response (200):** Full `ScoutResult` object as JSON (see `models-schemas.md` for structure).

**Error responses:**

| Status | Condition |
|--------|-----------|
| 404 | Job not found |
| 500 | Job failed (includes error detail) |
| 202 | Job still in progress |

**Example:**
```bash
curl "http://localhost:8000/api/result/a1b2c3d4-e5f6-7890-abcd-ef1234567890"
```

---

### `GET /api/jobs`

List all jobs, most recent first.

**Response (200):**
```json
[
  {
    "job_id": "a1b2c3d4-...",
    "ticker": "AAPL",
    "status": "completed",
    "percent": 100,
    "created_at": "2025-01-15T14:30:00+00:00"
  },
  {
    "job_id": "e5f6a7b8-...",
    "ticker": "NVDA",
    "status": "running",
    "percent": 60,
    "created_at": "2025-01-15T14:25:00+00:00"
  }
]
```

**Example:**
```bash
curl "http://localhost:8000/api/jobs"
```

---

### `GET /api/health`

Health check endpoint.

**Response (200):**
```json
{
  "status": "healthy",
  "timestamp": "2025-01-15T14:30:00+00:00",
  "chart_source": "tradingview",
  "research_enabled": true
}
```

**Example:**
```bash
curl "http://localhost:8000/api/health"
```

---

### `GET /api/artifacts/{job_id}/screenshots/{filename}`

Serve screenshot PNG files. Defined in `app/main.py`.

**URL construction:**
```
/api/artifacts/{job_id}/screenshots/{job_id}_{ticker}_{timeframe}.png
```

**Response:** `FileResponse` with `media_type="image/png"`

**Error (404):** Screenshot not found.

---

### `GET /api/artifacts/{job_id}/json/{filename}`

Serve JSON artifact files. Defined in `app/main.py`.

**URL construction:**
```
/api/artifacts/{job_id}/json/final_result.json
/api/artifacts/{job_id}/json/vision_1D.json
/api/artifacts/{job_id}/json/expert_analysis_v1.json
```

**Response:** `FileResponse` with `media_type="application/json"`

**Error (404):** Artifact not found.

---

## Data Flow

```
Client                         Router (scout.py)              Services
  │                                  │                           │
  │  POST /scout?ticker=AAPL         │                           │
  ├─────────────────────────────────▶│                           │
  │                                  │  Creates job in jobs{}    │
  │  {job_id, status: "queued"}      │  Starts background task   │
  │◀─────────────────────────────────│                           │
  │                                  │  run_scout_pipeline()     │
  │  GET /status/{job_id}            │──────────────────────────▶│
  ├─────────────────────────────────▶│                           │
  │  {status: "running", percent: 40}│                           │
  │◀─────────────────────────────────│                           │
  │         ... (polling) ...        │                           │
  │  GET /result/{job_id}            │                           │
  ├─────────────────────────────────▶│                           │
  │  {full ScoutResult}              │                           │
  │◀─────────────────────────────────│                           │
```
