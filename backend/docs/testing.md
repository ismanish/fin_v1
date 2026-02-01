# Testing Reference

> **Files:** `tests/test_api.py`, `tests/test_agents.py`, `tests/test_vision.py`, `tests/test_automation.py`
> **Purpose:** Test suite covering API endpoints, agent schema validation, orchestration loop logic, vision model serialization, and artifact storage.
> **Dependencies:** `pytest`, `pytest-asyncio`, `unittest.mock`, `fastapi.testclient`

---

## How to Run Tests

```bash
# Run all tests
cd backend
pytest -v

# Run a specific test file
pytest tests/test_api.py -v

# Run a specific test case
pytest tests/test_api.py -k test_health -v

# Run with coverage
pytest --cov=app -v

# Run browser tests (requires Playwright and Chromium installed)
RUN_BROWSER_TESTS=1 pytest tests/test_automation.py -v
```

---

## test_api.py — API Integration Tests

> **File:** `tests/test_api.py`
> **Fixture:** `client` — `TestClient(app)` for synchronous HTTP calls

### Shared Fixture

```python
@pytest.fixture
def client():
    return TestClient(app)
```

### Test Cases

#### `test_health_endpoint(client)`
**Verifies:** `GET /api/health` returns 200 with `status`, `timestamp`, and `chart_source`.

```python
response = client.get("/api/health")
assert response.status_code == 200
assert data["status"] == "healthy"
```

---

#### `test_scout_endpoint_starts_job(client)`
**Verifies:** `POST /api/scout?ticker=AAPL` creates a job with `job_id`, `status="queued"`, and correct `ticker`.

**Mocks:** `run_scout_pipeline` is patched to prevent the background task from actually running.

---

#### `test_scout_endpoint_invalid_ticker(client)`
**Verifies:** `POST /api/scout?ticker=` (empty ticker) returns 422 or 400.

---

#### `test_status_endpoint_not_found(client)`
**Verifies:** `GET /api/status/non-existent-job-id` returns 404.

---

#### `test_result_endpoint_not_found(client)`
**Verifies:** `GET /api/result/non-existent-job-id` returns 404.

---

#### `test_status_endpoint_returns_progress(client)`
**Verifies:** After creating a job via `POST /scout`, `GET /status/{job_id}` returns proper progress info with `job_id`, `ticker`, `status`, and `progress.percent`.

---

#### `test_jobs_list_endpoint(client)`
**Verifies:** After creating 2 jobs (AAPL, NVDA), `GET /api/jobs` returns a list containing both tickers.

---

#### `test_scout_with_research_param(client)`
**Verifies:** `POST /api/scout?ticker=AAPL&include_research=false` works correctly.

---

## test_agents.py — Agent Schema & Orchestration Tests

> **File:** `tests/test_agents.py`
> **Dependencies:** `pytest-asyncio` for async tests, `unittest.mock` for mocking agents

### Test Cases

#### `test_expert_output_schema()`
**Verifies:** `ExpertAnalysis` can be constructed from a realistic JSON-like dict matching the schema.

Validates:
- `recommendation == Recommendation.BUY`
- `confidence == 0.78`
- `trade_timeframe == TradeTimeframe.SWING`
- `setup_type == SetupType.BREAKOUT`
- `entry_plan.entry_type == EntryType.LIMIT`
- `entry_plan.entry_price == 190.50`
- `stop_loss.price == 185.00`
- `len(evidence_points) == 2`
- `len(evidence_map) == 1`

---

#### `test_validator_approve_flow()`
**Verifies:** APPROVE path produces valid `ValidatorReview` schema.

Validates:
- `status == ValidationStatus.APPROVE`
- `validation_checks.logical_consistency.passed is True`
- `confidence_adjustment.adjusted == 0.78`
- `len(issues_found) == 0`

---

#### `test_validator_revise_flow()`
**Verifies:** REVISE path with feedback produces valid schema.

Validates:
- `status == ValidationStatus.REVISE`
- `timeframe_alignment.passed is False`
- `len(issues_found) == 2`
- `len(requested_changes) == 2`
- `confidence_adjustment.adjusted == 0.70`

---

#### `test_max_revision_cycles()` (async)
**Verifies:** The orchestrator loop stops at max cycles.

**Setup:**
- `max_cycles = 2`
- Mock Expert always returns a BUY recommendation
- Mock Validator always returns REVISE

**Assertions:**
- `len(history) == 3` (max_cycles + 1)
- Expert `analyze()` called 3 times
- Validator `validate()` called 3 times
- Final amendments contain "WARNING"

---

#### `test_approve_stops_loop()` (async)
**Verifies:** The loop stops immediately when the Validator approves.

**Setup:**
- Mock Validator returns APPROVE on first attempt

**Assertions:**
- `len(history) == 1` (only 1 cycle)
- Expert called once
- `validator.status == ValidationStatus.APPROVE`

---

## test_vision.py — Vision Model Tests

> **File:** `tests/test_vision.py`
> **Purpose:** Tests VisionAnalysis model serialization, deserialization, and default handling.

### Test Cases

#### `test_vision_json_schema_valid()`
**Verifies:** A complete VisionAnalysis can be constructed from a full JSON-like dict.

Validates all fields including:
- `trend.direction == TrendDirection.BULLISH`
- `trend.strength == TrendStrength.STRONG`
- `key_levels.support` has 2 entries
- `indicators.rsi.value == 65`
- `indicators.macd.signal_cross == SignalCross.BULLISH`
- `indicators.volume == VolumeLevel.ABOVE_AVERAGE`
- `patterns` has 2 entries
- `confidence == 0.75`

---

#### `test_vision_parser_handles_missing_fields()`
**Verifies:** VisionAnalysis gracefully handles minimal input (only `timeframe` provided).

Validates defaults:
- `trend.direction == TrendDirection.SIDEWAYS`
- `trend.strength == TrendStrength.MODERATE`
- `confidence == 0.5`
- `patterns == []`
- `observations == []`

---

#### `test_vision_analysis_serialization()`
**Verifies:** VisionAnalysis round-trips through `model_dump()` and back.

```python
data = analysis.model_dump()
restored = VisionAnalysis(**data)
assert restored.timeframe == "1M"
```

---

#### `test_vision_all_enum_values()`
**Verifies:** All `TrendDirection` and `RSICondition` enum values can be used to construct valid VisionAnalysis instances.

---

## test_automation.py — Artifact Storage & Browser Tests

> **File:** `tests/test_automation.py`
> **Fixtures:** `temp_artifacts_dir` (temp directory), `artifact_store` (ArtifactStore with temp dir)

### Shared Fixtures

```python
@pytest.fixture
def temp_artifacts_dir():
    with tempfile.TemporaryDirectory() as tmpdir:
        yield tmpdir

@pytest.fixture
def artifact_store(temp_artifacts_dir):
    return ArtifactStore(base_dir=temp_artifacts_dir)
```

### Test Cases

#### `test_artifact_store_directories(artifact_store)`
**Verifies:** `screenshots_dir()`, `json_dir()`, and `logs_dir()` all create directories that exist and have the correct names.

---

#### `test_artifact_store_save_screenshot(artifact_store)`
**Verifies:** `save_screenshot()` writes bytes to disk and the file can be read back.

---

#### `test_artifact_store_save_json(artifact_store)`
**Verifies:** `save_json()` writes JSON to disk and `get_json()` reads it back correctly (including nested structures).

---

#### `test_artifact_store_save_failure(artifact_store)`
**Verifies:** `save_failure_artifacts()` creates:
- `failure_screenshot.png` — With the provided bytes
- `page_dump.html` — With the provided HTML
- `error.txt` — With the error type name and message

---

#### `test_artifact_store_append_log(artifact_store)`
**Verifies:** `append_log()` creates `job.log` and appends multiple timestamped messages.

---

#### `test_artifact_store_list_screenshots(artifact_store)`
**Verifies:** `list_screenshots()` returns all PNG filenames after saving multiple screenshots.

---

#### `test_chart_capture_service_init()` (async)
**Verifies:** `ChartCaptureService` initializes with config values (`headless=True`, valid `primary_source`).

---

#### `test_chart_capture_tradingview()` (async, conditional)
**Skip condition:** Requires `RUN_BROWSER_TESTS=1` environment variable.

**Verifies:** Can actually open TradingView in Playwright, wait for load, take a screenshot, and confirm it's a valid PNG (magic bytes check).

---

#### `test_chart_capture_fallback()` (async, conditional)
**Skip condition:** Requires `RUN_BROWSER_TESTS=1` environment variable.

**Verifies:** Can open Yahoo Finance in Playwright and take a valid screenshot.
