# Stock Market Opportunity Scout — Backend

> **Path:** `backend/`
> **Purpose:** FastAPI-based backend that orchestrates a multi-agent stock analysis pipeline combining browser automation, AI vision analysis, web research, and LLM-powered trade recommendations.
> **Tech Stack:** Python 3.11+, FastAPI, Playwright, OpenAI GPT-4o, mplfinance, Pydantic v2, httpx, Tavily/SerpAPI

---

## Architecture Overview

```
POST /api/scout?ticker=AAPL
        │
        ▼
┌──────────────────────────────────────────────────────────────────────┐
│                     run_scout_pipeline (background task)             │
│                                                                      │
│  Step 1: Chart Capture                                               │
│  ┌─────────────────┐     fallback     ┌──────────────────────┐      │
│  │ ChartCaptureService │──────────────▶│ ChartGeneratorService │     │
│  │  (Playwright)      │               │  (Yahoo API + mplfinance)│  │
│  └─────────────────┘                  └──────────────────────┘      │
│           │                                      │                   │
│           └──────────────┬───────────────────────┘                   │
│                          ▼                                           │
│  Step 2: Vision Analysis                                             │
│  ┌─────────────────────────┐                                        │
│  │    VisionAnalyzer        │  GPT-4o vision on each screenshot     │
│  │    (4 timeframes)        │                                        │
│  └─────────────────────────┘                                        │
│                          │                                           │
│                          ▼                                           │
│  Step 3: Research (optional)                                         │
│  ┌─────────────────────────┐                                        │
│  │    ResearchService       │  Tavily/SerpAPI + GPT-4o-mini         │
│  └─────────────────────────┘                                        │
│                          │                                           │
│                          ▼                                           │
│  Step 4 & 5: Agent Pipeline (with revision loop)                     │
│  ┌────────────────┐     ┌────────────────┐                          │
│  │ ExpertTraderAgent│◀──▶│ ValidatorAgent  │                         │
│  │  (analysis)      │    │  (review)       │                         │
│  └────────────────┘     └────────────────┘                          │
│           │                                                          │
│           └──▶ AgentOrchestrator (max 3 cycles)                     │
│                          │                                           │
│                          ▼                                           │
│                    ScoutResult                                       │
└──────────────────────────────────────────────────────────────────────┘
```

---

## Directory Structure

```
backend/
├── app/
│   ├── __init__.py
│   ├── main.py                          # FastAPI app entry point, CORS, lifespan, static file routes
│   ├── config.py                        # Settings class (pydantic-settings), env var loading
│   ├── models/
│   │   ├── __init__.py
│   │   └── schemas.py                   # All Pydantic models & enums (Vision, Expert, Validator, etc.)
│   ├── routers/
│   │   ├── __init__.py
│   │   └── scout.py                     # API routes: /scout, /status, /result, /jobs, /health
│   ├── services/
│   │   ├── __init__.py
│   │   ├── automation/
│   │   │   ├── __init__.py
│   │   │   ├── chart_capture.py         # Browser automation (Playwright) for chart screenshots
│   │   │   ├── chart_generator.py       # API-based chart generation (Yahoo Finance + mplfinance)
│   │   │   └── selectors.py             # Site-specific URL templates and timeframe mappings
│   │   ├── vision/
│   │   │   ├── __init__.py
│   │   │   └── analyzer.py              # GPT-4o vision analysis of chart screenshots
│   │   ├── research/
│   │   │   ├── __init__.py
│   │   │   └── searcher.py              # Web research via Tavily/SerpAPI + AI insight extraction
│   │   └── agents/
│   │       ├── __init__.py
│   │       ├── expert.py                # Expert Trader Agent — produces trade recommendations
│   │       ├── validator.py             # Validator Agent — reviews and validates expert analysis
│   │       └── orchestrator.py          # Orchestrates Expert→Validator revision loop
│   ├── storage/
│   │   ├── __init__.py
│   │   └── artifacts.py                 # File-based artifact storage (screenshots, JSON, logs)
│   └── utils/
│       ├── __init__.py
│       └── helpers.py                   # Utility functions (utc_now, setup_logging)
├── tests/
│   ├── __init__.py
│   ├── test_api.py                      # API endpoint integration tests
│   ├── test_agents.py                   # Agent schema & orchestration loop tests
│   ├── test_vision.py                   # Vision model serialization tests
│   └── test_automation.py               # Artifact storage & browser automation tests
├── artifacts/                           # Runtime artifact storage (git-ignored)
├── requirements.txt                     # Python dependencies
└── .env                                 # Environment variables (not committed)
```

---

## Environment Variables

| Variable | Type | Default | Required | Description |
|----------|------|---------|----------|-------------|
| `OPENAI_API_KEY` | `str` | `""` | Yes | OpenAI API key for GPT-4o and GPT-4o-mini |
| `OPENAI_MODEL` | `str` | `"gpt-4o"` | No | Model for vision and agent calls |
| `SERPAPI_API_KEY` | `str` | `None` | No | SerpAPI key for web research (alt: `SERPAPI_KEY`) |
| `SERPAPI_KEY` | `str` | `None` | No | Alternate SerpAPI env var name |
| `TAVILY_API_KEY` | `str` | `None` | No | Tavily API key (preferred over SerpAPI) |
| `HEADLESS_MODE` | `bool` | `True` | No | Run Playwright browser in headless mode |
| `BROWSER_TIMEOUT` | `int` | `30000` | No | Browser navigation timeout in ms |
| `CHART_SOURCE` | `str` | `"tradingview"` | No | Primary chart source (`tradingview` or `yahoo`) |
| `FALLBACK_CHART_SOURCE` | `str` | `"yahoo"` | No | Fallback chart source |
| `BACKEND_HOST` | `str` | `"0.0.0.0"` | No | Server bind host |
| `BACKEND_PORT` | `int` | `8000` | No | Server bind port |
| `CORS_ORIGINS` | `str` | `'["http://localhost:3000","http://localhost:5173"]'` | No | JSON array of allowed CORS origins |
| `MAX_REVISION_CYCLES` | `int` | `2` | No | Max Expert→Validator revision loops |
| `ENABLE_RESEARCH` | `bool` | `True` | No | Enable web research step |
| `ARTIFACTS_DIR` | `str` | `"./artifacts"` | No | Directory for storing job artifacts |

---

## Quick Start

```bash
# 1. Install Python dependencies
cd backend
pip install -r requirements.txt

# 2. Install Playwright browsers
playwright install chromium

# 3. Create .env file
cp .env.example .env   # Then edit with your API keys

# 4. Run the server
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

---

## API Endpoint Summary

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/scout?ticker=AAPL` | Start a new scouting job |
| `GET` | `/api/status/{job_id}` | Get job progress and status |
| `GET` | `/api/result/{job_id}` | Get completed job results |
| `GET` | `/api/jobs` | List all jobs (most recent first) |
| `GET` | `/api/health` | Health check |
| `GET` | `/api/artifacts/{job_id}/screenshots/{filename}` | Serve screenshot files |
| `GET` | `/api/artifacts/{job_id}/json/{filename}` | Serve JSON artifact files |

---

## Artifact Directory Structure

After a successful job, the artifact directory contains:

```
artifacts/
└── <job_id>/
    ├── screenshots/
    │   ├── <job_id>_AAPL_1D.png
    │   ├── <job_id>_AAPL_1W.png
    │   ├── <job_id>_AAPL_1M.png
    │   └── <job_id>_AAPL_1Y.png
    ├── json/
    │   ├── vision_1D.json
    │   ├── vision_1W.json
    │   ├── vision_1M.json
    │   ├── vision_1Y.json
    │   ├── research.json
    │   ├── expert_analysis_v1.json
    │   ├── expert_analysis_v2.json      # (if revision occurred)
    │   ├── validator_review_v1.json
    │   ├── validator_review_v2.json     # (if revision occurred)
    │   └── final_result.json
    └── logs/
        └── job.log
```

---

## Dependencies

| Package | Purpose |
|---------|---------|
| `fastapi` | Web framework |
| `uvicorn` | ASGI server |
| `playwright` | Browser automation for chart screenshots |
| `openai` | GPT-4o / GPT-4o-mini API client |
| `mplfinance` | Candlestick chart rendering |
| `httpx` | Async HTTP client for Yahoo Finance API |
| `pydantic` / `pydantic-settings` | Data models and settings management |
| `tavily-python` | Tavily search API client |
| `google-search-results` | SerpAPI client |
| `pillow` | Image processing |
| `pytest` / `pytest-asyncio` | Testing framework |
