# Storage, Configuration & Utilities

> **Files:** `app/storage/artifacts.py` + `app/utils/helpers.py` + `app/config.py`
> **Purpose:** Artifact storage for screenshots/JSON/logs, application configuration via environment variables, and shared utility functions.

---

## ArtifactStore (`app/storage/artifacts.py`)

> **Dependencies:** `json`, `logging`, `datetime`, `pathlib.Path`, `app.config.settings`

File-based artifact storage that organizes job outputs into a structured directory hierarchy.

### `__init__(self, base_dir: str | None = None)`

**Parameters:**
- `base_dir` — Optional override for the base artifacts directory. Defaults to `settings.artifacts_path` (which resolves from `ARTIFACTS_DIR` env var, default `"./artifacts"`).

```python
self.base_dir = Path(base_dir) if base_dir else settings.artifacts_path
```

---

### `job_dir(self, job_id: str) -> Path`
Returns the root directory for a specific job: `{base_dir}/{job_id}/`

### `screenshots_dir(self, job_id: str) -> Path`
Returns and creates (if needed) the screenshots directory: `{base_dir}/{job_id}/screenshots/`

Creates parent directories with `mkdir(parents=True, exist_ok=True)`.

### `json_dir(self, job_id: str) -> Path`
Returns and creates the JSON artifacts directory: `{base_dir}/{job_id}/json/`

### `logs_dir(self, job_id: str) -> Path`
Returns and creates the logs directory: `{base_dir}/{job_id}/logs/`

---

### `save_screenshot(self, job_id: str, filename: str, data: bytes) -> Path`

**Purpose:** Save a screenshot PNG to the screenshots directory.

**Parameters:**
- `job_id` — Job identifier
- `filename` — File name (e.g., `"job123_AAPL_1D.png"`)
- `data` — Raw PNG bytes

**Returns:** `Path` — Absolute path to the saved file.

**Side effects:** Writes bytes to disk, logs the save path.

**Example:**
```python
path = artifact_store.save_screenshot("job123", "job123_AAPL_1D.png", screenshot_bytes)
# -> artifacts/job123/screenshots/job123_AAPL_1D.png
```

---

### `save_json(self, job_id: str, filename: str, data: dict) -> Path`

**Purpose:** Save a JSON artifact to the json directory.

**Parameters:**
- `job_id` — Job identifier
- `filename` — File name (e.g., `"vision_1D.json"`)
- `data` — Dictionary to serialize as JSON

**Returns:** `Path` — Absolute path to the saved file.

**Side effects:** Writes JSON text (indented, with `default=str` for datetime serialization) to disk.

**Example:**
```python
path = artifact_store.save_json("job123", "expert_analysis_v1.json", analysis.model_dump())
# -> artifacts/job123/json/expert_analysis_v1.json
```

---

### `save_log(self, job_id: str, filename: str, content: str) -> Path`

**Purpose:** Save a text log file.

**Parameters:**
- `job_id` — Job identifier
- `filename` — File name (e.g., `"pipeline_error.txt"`)
- `content` — Text content to write

**Returns:** `Path` — Absolute path to the saved file.

**Example:**
```python
artifact_store.save_log("job123", "pipeline_error.txt", "2025-01-15T14:30:00\nRuntimeError: ...")
```

---

### `append_log(self, job_id: str, message: str) -> None`

**Purpose:** Append a timestamped log message to the job's `job.log` file.

**Parameters:**
- `job_id` — Job identifier
- `message` — Log message string

**Side effects:** Opens `{logs_dir}/job.log` in append mode and writes:
```
2025-01-15 14:30:00 | INFO | Starting chart capture...
```

**Example:**
```python
artifact_store.append_log("job123", "INFO | Starting chart capture...")
# Appends: "2025-01-15 14:30:00 | INFO | Starting chart capture...\n"
```

---

### `get_screenshot_path(self, job_id: str, filename: str) -> Path`

**Purpose:** Get the path to a screenshot file (does not verify existence).

**Returns:** `Path` — `{screenshots_dir}/{filename}`

---

### `get_json(self, job_id: str, filename: str) -> dict | None`

**Purpose:** Read and parse a JSON artifact file.

**Returns:** Parsed dict if file exists, `None` if not.

**Example:**
```python
data = artifact_store.get_json("job123", "vision_1D.json")
if data:
    print(data["trend"]["direction"])  # "BULLISH"
```

---

### `list_screenshots(self, job_id: str) -> list[str]`

**Purpose:** List all PNG files in the job's screenshots directory.

**Returns:** List of filenames (e.g., `["job123_AAPL_1D.png", "job123_AAPL_1W.png"]`).

---

### `save_failure_artifacts(self, job_id, screenshot_data, html_content, error) -> None`

**Purpose:** Save diagnostic artifacts when a capture or pipeline step fails.

**Parameters:**
- `job_id` — Job identifier
- `screenshot_data: bytes | None` — Browser screenshot at time of failure
- `html_content: str | None` — Page HTML at time of failure
- `error: Exception` — The exception that occurred

**Files saved (in the logs directory):**
- `failure_screenshot.png` — If screenshot data provided
- `page_dump.html` — If HTML content provided
- `error.txt` — Always saved, contains:
  ```
  2025-01-15T14:30:00+00:00
  RuntimeError: Page load timed out
  ```

**Example:**
```python
artifact_store.save_failure_artifacts(
    "job123",
    screenshot_bytes,
    page_html,
    RuntimeError("Chart element not found")
)
# Creates:
#   artifacts/job123/logs/failure_screenshot.png
#   artifacts/job123/logs/page_dump.html
#   artifacts/job123/logs/error.txt
```

---

### Module-Level Singleton

```python
artifact_store = ArtifactStore()
```

---

## helpers.py (`app/utils/helpers.py`)

> **Dependencies:** `logging`, `sys`, `datetime`

### `utc_now() -> str`

**Purpose:** Return the current UTC time as an ISO 8601 string.

**Returns:** `str` — e.g., `"2025-01-15T14:30:00+00:00"`

**Implementation:**
```python
def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()
```

**Usage:** Called throughout the codebase for timestamps on jobs, logs, and artifacts.

---

### `setup_logging(level: str = "INFO") -> None`

**Purpose:** Configure the root logger for the application.

**Parameters:**
- `level` — Log level string (default: `"INFO"`)

**Configuration:**
| Setting | Value |
|---------|-------|
| Format | `%(asctime)s \| %(levelname)s \| %(name)s \| %(message)s` |
| Date format | `%Y-%m-%d %H:%M:%S` |
| Stream | `sys.stdout` |

**Output example:**
```
2025-01-15 14:30:00 | INFO | app.routers.scout | Job started for ticker: AAPL
2025-01-15 14:30:05 | ERROR | app.services.automation.chart_capture | Failed to capture 1D for AAPL: timeout
```

**Called from:** `app/main.py` at module import time.

---

## config.py (`app/config.py`)

> **Dependencies:** `json`, `pathlib.Path`, `pydantic_settings.BaseSettings`

### Class: Settings

Pydantic Settings class that loads configuration from environment variables and `.env` files.

#### API Keys
| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `openai_api_key` | `str` | `""` | OpenAI API key |
| `openai_model` | `str` | `"gpt-4o"` | OpenAI model name |
| `serpapi_api_key` | `str \| None` | `None` | SerpAPI key (primary env var) |
| `serpapi_key` | `str \| None` | `None` | SerpAPI key (alternate env var) |
| `tavily_api_key` | `str \| None` | `None` | Tavily API key |

#### Browser Automation
| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `headless_mode` | `bool` | `True` | Run browser headless |
| `browser_timeout` | `int` | `30000` | Navigation timeout (ms) |
| `chart_source` | `str` | `"tradingview"` | Primary chart source |
| `fallback_chart_source` | `str` | `"yahoo"` | Fallback chart source |

#### Backend
| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `backend_host` | `str` | `"0.0.0.0"` | Server bind host |
| `backend_port` | `int` | `8000` | Server bind port |
| `cors_origins` | `str` | `'["http://localhost:3000","http://localhost:5173"]'` | CORS origins (JSON string) |

#### Pipeline
| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `max_revision_cycles` | `int` | `2` | Max Expert→Validator loops |
| `enable_research` | `bool` | `True` | Enable web research step |

#### Storage
| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `artifacts_dir` | `str` | `"./artifacts"` | Artifact storage directory |

#### Timeframes
Default timeframe configuration:
```python
timeframes: list[dict] = [
    {"label": "1D", "candle": "15m", "lookback": "2 days"},
    {"label": "1W", "candle": "1h",  "lookback": "7 days"},
    {"label": "1M", "candle": "1d",  "lookback": "30 days"},
    {"label": "1Y", "candle": "1w",  "lookback": "365 days"},
]
```

#### Indicators
Default indicators to add to charts:
```python
indicators: list[str] = ["EMA9", "EMA20", "EMA50", "RSI14", "MACD"]
```

---

### Computed Properties

#### `cors_origins_list -> list[str]`
Parses the `cors_origins` JSON string into a list. Handles both string and list inputs:
```python
@property
def cors_origins_list(self) -> list[str]:
    if isinstance(self.cors_origins, list):
        return self.cors_origins
    return json.loads(self.cors_origins)
# Returns: ["http://localhost:3000", "http://localhost:5173"]
```

#### `effective_serpapi_key -> str | None`
Returns whichever SerpAPI key is set (prefers `serpapi_api_key` over `serpapi_key`):
```python
@property
def effective_serpapi_key(self) -> str | None:
    return self.serpapi_api_key or self.serpapi_key
```

#### `artifacts_path -> Path`
Converts the `artifacts_dir` string to a `Path` object:
```python
@property
def artifacts_path(self) -> Path:
    return Path(self.artifacts_dir)
```

---

### .env File Resolution

The settings class searches for `.env` files in this order:
1. `backend/.env` — The backend directory (where `app/` is)
2. `project_root/.env` — The parent directory of backend

```python
_backend_dir = Path(__file__).resolve().parent.parent  # backend/
_project_root = _backend_dir.parent                     # fin_v1/

_env_file = _backend_dir / ".env"
if not _env_file.exists():
    _env_file = _project_root / ".env"
```

### Model Config
```python
model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}
```
- `extra="ignore"` — Unknown environment variables are silently ignored (won't cause errors)

### Module-Level Singleton
```python
settings = Settings(_env_file=str(_env_file) if _env_file.exists() else ".env")
```
