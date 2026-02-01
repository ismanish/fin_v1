# Stock Market Opportunity Scout — Application Flow

## 1. High-Level Architecture

- **Backend**: FastAPI (Python) serving a REST API
- **Frontend**: React (Vite) single-page application
- **Pipeline execution**: Background tasks via FastAPI `BackgroundTasks` — the API returns a `job_id` immediately and the 5-step pipeline runs asynchronously
- **Storage**: File-based artifact storage (PNGs, JSON, logs) under `artifacts/{job_id}/`; in-memory dict for job state (not persisted across restarts)
- **AI models**: OpenAI GPT-4o (vision analysis, expert agent, validator agent) and GPT-4o-mini (company name resolution, theme extraction)

---

## 2. API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/api/scout?ticker=X&include_research=true` | Start a scouting pipeline; returns `{job_id, status, ticker}` immediately |
| `GET`  | `/api/status/{job_id}` | Poll for progress (current step, percent, steps completed/remaining, last 50 logs) |
| `GET`  | `/api/result/{job_id}` | Final `ScoutResult` JSON (only when `status=completed`; returns 202 if still running, 500 if failed) |
| `GET`  | `/api/jobs` | List all jobs (most recent first) with id, ticker, status, percent |
| `GET`  | `/api/health` | Health check (chart source, research enabled) |
| `GET`  | `/api/artifacts/{job_id}/screenshots/{filename}` | Serve PNG screenshot files |
| `GET`  | `/api/artifacts/{job_id}/json/{filename}` | Serve JSON artifact files |

Defined in: `app/main.py:54-69` (artifact routes) and `app/routers/scout.py:208-314` (all other routes).

---

## 3. The 5-Step Pipeline

The pipeline runs inside `run_scout_pipeline()` (`app/routers/scout.py:68`). Each step updates job progress and writes artifacts to disk.

### Step 1 — Chart Capture (`chart_capture_service`)

**Primary path**: Browser automation via Playwright (`app/services/automation/chart_capture.py`)

- Launches headless Chromium with a 1920x1080 viewport
- Captures all 4 timeframes **in parallel** (`asyncio.gather`)
- For each timeframe, attempts sources in order:
  1. **TradingView** (primary, 2 attempts) — navigates to `tradingview.com/chart/?symbol={ticker}`, sets the date-range button, attempts to add EMA/RSI/MACD indicators via the Indicators dialog
  2. **Yahoo Finance** (fallback, 2 attempts) — navigates to `finance.yahoo.com/chart/{ticker}` with range/interval URL params
  3. **Finviz** (last resort) — downloads the static chart image from `finviz.com/chart.ashx`

**Fallback path**: API-generated charts (`app/services/automation/chart_generator.py`)

- If the entire browser capture fails (e.g., Playwright not installed), falls back to programmatic chart generation
- Fetches OHLCV data from Yahoo Finance chart API (`query2.finance.yahoo.com` then `query1.finance.yahoo.com`)
- Computes technical indicators with pure pandas: EMA(9, 20, 50), RSI(14), MACD(12, 26, 9)
- Renders candlestick charts with `mplfinance` including indicator overlays and sub-panels

**Output**: 4 PNG screenshots (1D, 1W, 1M, 1Y) saved to `artifacts/{job_id}/screenshots/`

### Step 2 — Vision Analysis (`vision_analyzer`)

Defined in `app/services/vision/analyzer.py`.

- Each screenshot is read as bytes, base64-encoded, and sent to **GPT-4o** with a detailed system prompt
- The vision model extracts structured technical analysis data:
  - Trend direction, structure, and strength
  - Key support/resistance levels
  - Indicator readings (EMA alignment, RSI value/condition/divergence, MACD histogram/signal cross)
  - Volume assessment
  - Chart patterns observed
  - Confidence score

**Output**: 4 `VisionAnalysis` JSON files saved as `vision_{timeframe}.json`

### Step 3 — Research (`research_service`, optional)

Defined in `app/services/research/searcher.py`. Only runs when `include_research=true` AND `enable_research` is set in config.

1. **Company name resolution**: GPT-4o-mini resolves ticker to full company name (e.g., `AAPL` → `Apple Inc.`)
2. **Web search**: Runs 5 queries via **Tavily** (preferred) or **SerpAPI** (fallback):
   - `"{ticker} stock news today"`
   - `"{ticker} technical analysis"`
   - `"{ticker} earnings"`
   - `"{ticker} analyst rating"`
   - `"{company_name} latest news"`
3. **AI insight extraction**: GPT-4o-mini processes the search results to extract:
   - 3-5 key themes (e.g., "earnings beat", "analyst upgrade")
   - 2-3 sentence sentiment summary
   - Event risk (next earnings date, upcoming catalysts)
4. **Keyword fallback**: If AI extraction fails, a keyword-based theme extractor maps headline words to themes

**Output**: `ResearchResult` JSON saved as `research.json`

### Step 4 & 5 — Multi-Agent Analysis Loop (`orchestrator`)

Defined in `app/services/agents/orchestrator.py`.

The orchestrator manages a revision loop between two GPT-4o agents:

**Expert Agent** (`app/services/agents/expert.py`)
- Persona: "Expert Technical Trader with 20+ years of experience"
- Receives: vision analyses (all 4 timeframes) + research data + validator feedback (if revision cycle)
- Produces: `ExpertAnalysis` — recommendation (BUY/SELL/WAIT), confidence, entry plan, stop loss, take profit targets, risk notes, evidence map

**Validator Agent** (`app/services/agents/validator.py`)
- Persona: "Senior Trader and Risk Manager with 30+ years of experience"
- Receives: expert analysis + vision analyses (but **not** raw research data)
- Reviews against 6 criteria: logical consistency, risk assessment, timeframe alignment, missed signals, bias detection, market context
- Produces: `ValidatorReview` — APPROVE or REVISE status, issues found, requested changes, risk flags, confidence adjustment

**Revision loop**:
1. Expert produces analysis
2. Validator reviews it
3. If REVISE → validator feedback is fed back to the expert for the next cycle
4. Loop continues for up to `max_revision_cycles` (default: 2) additional attempts
5. If max cycles reached without APPROVE, the last analysis is used with a warning amendment

**Output**: `expert_analysis_v{n}.json`, `validator_review_v{n}.json` for each cycle, plus `final_result.json`

---

## 4. Do Agents Use News/Research Data?

**YES — the Expert Agent receives and uses research/news data.**

Evidence chain:

1. `scout.py:149` — passes `research=research_result` to `orchestrator.run_analysis_pipeline()`
2. `orchestrator.py:49` — passes `research=research` to `expert_agent.analyze()`
3. `expert.py:91-92` — if `research` is not None, it is serialized to JSON and appended to the user prompt as `"--- Research Data ---"`
4. `expert.py:18` — the expert system prompt says: *"Analyze the provided chart analyses (4 timeframes) and research data to produce a trade recommendation"*

**The Validator Agent does NOT receive raw news data.** Its `validate()` method (`validator.py:58-64`) accepts only:
- `ticker`
- `expert_analysis`
- `vision_analyses`
- `attempt` number

The validator checks the expert's *reasoning* for logical consistency, risk assessment, bias, and missed signals — but it cannot independently cross-check news claims against the raw research data.

**Net effect**: News headlines, themes, sentiment, and event risk ARE factored into the expert's trade recommendation. The validator indirectly validates this by evaluating whether the expert's reasoning holds together. But there is an asymmetry — the validator cannot verify whether the expert accurately represented or cherry-picked from the research data.

---

## 5. Data Flow Diagram

```
POST /api/scout?ticker=AAPL&include_research=true
  |
  +-- Return {job_id, status: "queued"} immediately
  |
  +-- Background: run_scout_pipeline()
      |
      +-- Step 1: Chart Capture
      |   +-- Primary: Playwright browser automation
      |   |   +-- TradingView (2 attempts)
      |   |   +-- Yahoo Finance (2 attempts)
      |   |   +-- Finviz (last resort)
      |   +-- Fallback: Yahoo Finance API + mplfinance rendering
      |   -> 4 PNG screenshots (1D, 1W, 1M, 1Y)
      |
      +-- Step 2: Vision Analysis
      |   +-- Each PNG -> base64 -> GPT-4o with vision prompt
      |   -> 4 VisionAnalysis JSONs
      |
      +-- Step 3: Research (optional)
      |   +-- GPT-4o-mini: ticker -> company name
      |   +-- Tavily/SerpAPI: 5 search queries
      |   +-- GPT-4o-mini: extract themes, sentiment, event risk
      |   -> ResearchResult JSON
      |
      +-- Step 4 & 5: Multi-Agent Loop (up to max_revision_cycles + 1 iterations)
      |   |
      |   +-- Expert Agent (GPT-4o)
      |   |   Input: vision data + research data + validator feedback
      |   |   -> ExpertAnalysis JSON
      |   |
      |   +-- Validator Agent (GPT-4o)
      |   |   Input: expert output + vision data (NO research data)
      |   |   -> ValidatorReview JSON
      |   |
      |   +-- If REVISE -> feed validator feedback back to expert
      |   +-- If APPROVE or max cycles reached -> exit loop
      |
      +-- Final: ScoutResult assembled, saved as final_result.json
      +-- Job status set to COMPLETED (or FAILED on error)
```

---

## 6. Key File Map

| File | Role |
|------|------|
| `app/main.py` | FastAPI app creation, CORS middleware, lifespan logging, artifact-serving routes |
| `app/routers/scout.py` | API routes (`/scout`, `/status`, `/result`, `/jobs`, `/health`) + background pipeline orchestration |
| `app/config.py` | All settings via `pydantic-settings` (API keys, models, timeframes, indicators, browser config) |
| `app/models/schemas.py` | All Pydantic models and enums (`ScoutResult`, `VisionAnalysis`, `ExpertAnalysis`, `ValidatorReview`, etc.) |
| `app/services/automation/chart_capture.py` | Browser-based chart screenshots via Playwright (TradingView, Yahoo Finance, Finviz) |
| `app/services/automation/chart_generator.py` | API-based chart generation fallback (Yahoo Finance API + pandas + mplfinance) |
| `app/services/vision/analyzer.py` | GPT-4o vision analysis of chart screenshots |
| `app/services/research/searcher.py` | Web research via Tavily/SerpAPI + GPT-4o-mini insight extraction |
| `app/services/agents/expert.py` | Expert Trader Agent (GPT-4o) — produces trade recommendations |
| `app/services/agents/validator.py` | Validator Agent (GPT-4o) — reviews expert analysis for quality and risk |
| `app/services/agents/orchestrator.py` | Agent revision loop management |
| `app/storage/artifacts.py` | File-based artifact storage (screenshots, JSON, logs) |

---

## 7. Artifact Directory Structure

```
artifacts/{job_id}/
+-- screenshots/
|   +-- {job_id}_{ticker}_1D.png
|   +-- {job_id}_{ticker}_1W.png
|   +-- {job_id}_{ticker}_1M.png
|   +-- {job_id}_{ticker}_1Y.png
|
+-- json/
|   +-- vision_1D.json
|   +-- vision_1W.json
|   +-- vision_1M.json
|   +-- vision_1Y.json
|   +-- research.json                (if research enabled)
|   +-- expert_analysis_v1.json      (one per revision cycle)
|   +-- validator_review_v1.json     (one per revision cycle)
|   +-- final_result.json
|
+-- logs/
    +-- job.log                      (timestamped pipeline log)
    +-- pipeline_error.txt           (on failure)
    +-- failure_screenshot.png       (on capture failure)
    +-- page_dump.html               (on capture failure)
    +-- error.txt                    (on capture failure)
```
