# Stock Market Opportunity Scout — Technical Deep Dive

A reference document for the team explaining how the application works end-to-end, with concrete examples, prompts, and data flow at each stage.

---

## Table of Contents

1. [What Does This App Do?](#1-what-does-this-app-do)
2. [Architecture at a Glance](#2-architecture-at-a-glance)
3. [End-to-End Flow (with Example)](#3-end-to-end-flow-with-example)
4. [Step 1 — Chart Capture (Playwright Browser Automation)](#4-step-1--chart-capture-playwright-browser-automation)
5. [Step 2 — Vision Analysis (GPT-4o)](#5-step-2--vision-analysis-gpt-4o)
6. [Step 3 — Web Research (Tavily / SerpAPI)](#6-step-3--web-research-tavily--serpapi)
7. [Step 4 — Multi-Agent Trading Pipeline](#7-step-4--multi-agent-trading-pipeline)
8. [How the Frontend Works](#8-how-the-frontend-works)
9. [Artifact Storage & Audit Trail](#9-artifact-storage--audit-trail)
10. [Data Models (Pydantic Schemas)](#10-data-models-pydantic-schemas)
11. [API Reference](#11-api-reference)
12. [Configuration & Environment](#12-configuration--environment)
13. [Testing Strategy](#13-testing-strategy)
14. [Key Design Decisions](#14-key-design-decisions)

---

## 1. What Does This App Do?

The user enters a stock ticker (e.g. `AAPL`). The system then:

1. Opens a headless browser, navigates to a charting website, and **screenshots** the chart across 4 timeframes.
2. Sends each screenshot to **GPT-4o vision** to extract structured technical analysis (trend, indicators, support/resistance, patterns).
3. Optionally runs **web research** (news, earnings, analyst ratings) via Tavily or SerpAPI.
4. Feeds everything into a **two-agent pipeline**: an Expert Trader Agent proposes a trade plan, and a Senior Trader Validator Agent reviews it. If the validator disagrees, the expert revises (up to 2 revision cycles).
5. Returns a final **BUY / SELL / WAIT** recommendation with confidence score, entry/exit plan, evidence map, and risk notes.

**Critical design constraint**: No market-data APIs (Alpha Vantage, Polygon, Yahoo Finance API, etc.) are used. All price/chart data is acquired by visually rendering and screenshotting real charting websites.

---

## 2. Architecture at a Glance

```
                          React Frontend (Vite + Tailwind)
                                   |
                             REST API calls
                                   |
                          FastAPI Backend (Python)
                                   |
                    +--------------+--------------+
                    |              |              |
              Playwright     OpenAI GPT-4o   Tavily/SerpAPI
           (chart capture)  (vision + agents)  (web research)
                    |              |              |
                    +--------------+--------------+
                                   |
                         Artifact Storage (disk)
                     ./artifacts/{job_id}/
                       screenshots/ json/ logs/
```

**Request lifecycle:**

```
POST /api/scout?ticker=AAPL
      |
      v
  Creates UUID job_id, queues background task
      |
      v
  run_scout_pipeline(job_id, "AAPL")
      |
      +---> Step 1: Chart Capture (Playwright)        ~30-40s
      +---> Step 2: Vision Analysis (GPT-4o x4)       ~20-30s
      +---> Step 3: Research (Tavily)                  ~3-5s
      +---> Step 4: Expert Agent (GPT-4o)              ~8-10s
      +---> Step 5: Validator Agent (GPT-4o)           ~8-10s
      +---> (repeat 4+5 if REVISE, max 2 extra cycles)
      |
      v
  Job status -> "completed"
  Result available at GET /api/result/{job_id}
```

Total wall-clock time: **~60-120 seconds** per ticker.

---

## 3. End-to-End Flow (with Example)

Let's trace what happens when a user scouts **NVDA**.

### 3.1 User submits ticker

Frontend calls:
```
POST /api/scout?ticker=NVDA&include_research=true
```

Backend responds:
```json
{"job_id": "b475bf67-bad6-4f0c-8bfc-1255b9076bdc", "status": "queued", "ticker": "NVDA"}
```

The frontend navigates to `/job/b475bf67-...` and starts polling `GET /api/status/{job_id}` every 2 seconds.

### 3.2 Pipeline executes in background

The function `run_scout_pipeline()` in `app/routers/scout.py` runs as a FastAPI `BackgroundTask`. It updates an in-memory `jobs` dict at each step, which the status endpoint reads.

### 3.3 Pipeline completes

Status endpoint returns `status: "completed"`, frontend auto-redirects to `/results/b475bf67-...`, which fetches `GET /api/result/{job_id}` — a large JSON blob containing screenshots URLs, vision analyses, research, expert analysis, validator review, and the final recommendation.

**Real example output (from NVDA run):**
```
Final Recommendation: WAIT
Final Confidence: 0.70
Screenshots: [1D, 1W, 1M, 1Y]
Vision Analyses: 4
Research: available
Expert Recommendation: WAIT
Validator Status: APPROVE (first cycle)
Evidence Points: 4
Decision Trace: 4
```

---

## 4. Step 1 — Chart Capture (Playwright Browser Automation)

**Code:** `app/services/automation/chart_capture.py`

### What happens

A headless Chromium browser (via Playwright) navigates to a charting website, waits for the chart to render, and takes a 1920x1080 PNG screenshot.

### Timeframes captured

| Label | Candle Size | Lookback | Purpose |
|-------|-------------|----------|---------|
| 1D    | 15 min      | ~2 days  | Intraday momentum |
| 1W    | 1 hour      | ~7 days  | Short-term trend |
| 1M    | Daily       | ~30 days | Medium-term structure |
| 1Y    | Weekly      | ~365 days| Long-term trend |

### Fallback chain (3 sources, 3 retries each)

```
TradingView (primary)
    |-- attempt 1, 2, 3  (1s delay between retries)
    |-- if all fail:
    v
Yahoo Finance (fallback)
    |-- attempt 1, 2, 3
    |-- if all fail:
    v
Finviz (last resort - static chart images, most reliable)
    |-- if fails:
    v
Save failure artifacts (screenshot, HTML dump, error.txt)
Raise RuntimeError
```

### Example: TradingView capture

```python
# Pseudocode of _capture_tradingview()

page = await context.new_page()  # 1920x1080 viewport

# Navigate
await page.goto("https://www.tradingview.com/chart/?symbol=NVDA",
                wait_until="domcontentloaded", timeout=30000)
await page.wait_for_timeout(5000)  # let JS render

# Dismiss popups (cookies, modals)
for selector in ["button:has-text('Accept')", "button:has-text('Got it')"]:
    try: await page.locator(selector).first.click()
    except: pass

await page.wait_for_timeout(3000)  # chart fully rendered

# Screenshot
screenshot_bytes = await page.screenshot(full_page=False)
# Saved as: artifacts/{job_id}/screenshots/{job_id}_NVDA_1D.png
```

### On failure

When any capture fails, these debugging artifacts are saved:
- `failure_screenshot.png` — what the browser showed at the moment of failure
- `page_dump.html` — full HTML of the page
- `error.txt` — exception type, message, and timestamp

This is critical for debugging selector changes when charting sites update their UI.

---

## 5. Step 2 — Vision Analysis (GPT-4o)

**Code:** `app/services/vision/analyzer.py`

### What happens

Each of the 4 screenshots is sent to GPT-4o as a base64-encoded image. The model extracts structured technical analysis from what it *sees* in the chart.

### The prompt

**System prompt** (abridged):
```
You are an expert technical chart analyst. Analyze the provided
stock chart screenshot and extract structured technical analysis data.

You must output ONLY valid JSON matching this exact schema: { ... }

IMPORTANT:
- Base all analysis on what you can actually see in the chart
- If indicators are not visible, make your best estimate
- Be specific about price levels where possible
- Output ONLY the JSON object, no other text
```

**User prompt:**
```
Analyze this NVDA stock chart for the 1D timeframe. Extract all visible
technical analysis data including trend, support/resistance levels,
indicator readings (EMAs, RSI, MACD), volume analysis, and chart patterns.
```

**API call parameters:**
```python
model="gpt-4o"
temperature=0.1        # low temp for consistency
max_tokens=2000
image detail="high"    # full resolution analysis
```

### Example output (real, from AAPL 1Y run)

```json
{
  "timeframe": "1Y",
  "timestamp": "2026-01-31T20:23:15Z",
  "trend": {
    "direction": "BULLISH",
    "structure": "Higher highs and higher lows over the past year",
    "strength": "MODERATE"
  },
  "key_levels": {
    "support": [210.0, 195.0, 175.0],
    "resistance": [255.0, 260.0]
  },
  "indicators": {
    "ema_alignment": "BULLISH",
    "ema_9": "above price",
    "ema_20": "above price",
    "ema_50": "below price",
    "rsi": {
      "value": 52,
      "condition": "NEUTRAL",
      "divergence": "NONE"
    },
    "macd": {
      "histogram": "NEGATIVE",
      "signal_cross": "BEARISH",
      "divergence": "NONE"
    },
    "volume": "AVERAGE"
  },
  "patterns": ["consolidation", "higher lows"],
  "observations": [
    "Price is in a long-term uptrend but currently consolidating",
    "RSI is neutral suggesting no immediate overbought/oversold condition",
    "MACD has recently crossed bearish, indicating potential short-term weakness"
  ],
  "confidence": 0.7
}
```

### How JSON parsing works

GPT-4o sometimes wraps output in markdown (` ```json ... ``` `). The parser strips these markers before calling `json.loads()`. If parsing fails, a fallback `VisionAnalysis` with `confidence=0.1` is returned so the pipeline continues rather than crashing.

---

## 6. Step 3 — Web Research (Tavily / SerpAPI)

**Code:** `app/services/research/searcher.py`

### What happens

The system searches the web for recent news, analyst ratings, and earnings info about the ticker. This grounds the chart analysis with real-world context.

### Provider priority

```
1. Tavily (preferred)  — if TAVILY_API_KEY is set
2. SerpAPI             — if SERPAPI_API_KEY is set
3. Skip                — return empty ResearchResult with warning
```

### Search queries sent

```python
[
    "NVDA stock news today",
    "NVDA technical analysis",
    "NVDA earnings",
    "NVIDIA latest news"   # if company name known
]
```

### Example output

```json
{
  "ticker": "NVDA",
  "search_timestamp": "2026-01-31T20:35:00Z",
  "headlines": [
    {"title": "NVDA beats Q4 earnings estimates", "date": "2026-01-28", "source": "reuters.com"},
    {"title": "NVIDIA announces new AI chip", "date": "2026-01-30", "source": "cnbc.com"}
  ],
  "themes": ["earnings", "artificial intelligence", "product launch"],
  "sentiment_summary": "Generally bullish with strong earnings and AI momentum...",
  "sources": ["reuters.com", "cnbc.com", "seekingalpha.com"],
  "disclaimer": "Research summary may be incomplete. Verify with primary sources."
}
```

### Theme extraction

Headlines are scanned for keywords and mapped to themes:
- "earnings", "revenue", "profit" → `earnings`
- "upgrade" → `analyst upgrade`
- "AI" → `artificial intelligence`
- "acquisition", "merger" → `M&A`
- "layoff" → `restructuring`
- etc.

This is a simple keyword match (not ML-based), which is fast and sufficient for categorization.

---

## 7. Step 4 — Multi-Agent Trading Pipeline

**Code:** `app/services/agents/expert.py`, `validator.py`, `orchestrator.py`

This is the core Gen AI piece — a two-agent system with a feedback loop.

### Agent A: Expert Trader

**Role:** "Expert Technical Trader with 20+ years of experience"

**Input:** All 4 vision analyses + research data + validator feedback (if revision cycle)

**System prompt** (key parts):
```
TASK: Analyze the provided chart analyses (4 timeframes) and
research data to produce a trade recommendation.

REQUIREMENTS:
1. Base ALL conclusions on observable evidence from the charts
2. Provide specific price levels (not vague statements)
3. Consider alignment/conflict across timeframes
4. Assess risk explicitly

DO NOT:
- Make claims without supporting evidence
- Ignore conflicting signals across timeframes
- Provide vague recommendations like "monitor the stock"
```

**API call:** `gpt-4o`, temperature=0.2, max_tokens=3000

**Output structure:**

```json
{
  "recommendation": "WAIT",
  "confidence": 0.65,
  "confidence_rationale": "Mixed signals across timeframes",
  "time_of_trade": "After pullback to $245",
  "trade_timeframe": "SWING",
  "setup_type": "CONTINUATION",

  "entry_plan": {
    "trigger": "Break below 245.0 with volume confirmation",
    "entry_price": 244.0,
    "entry_type": "STOP"
  },

  "stop_loss": {
    "price": 255.0,
    "rationale": "Above recent consolidation highs",
    "risk_percent": 2.0
  },

  "take_profit": {
    "target_1": {"price": 230.0, "rationale": "Next support level"},
    "target_2": {"price": 220.0, "rationale": "Longer-term support"},
    "risk_reward": "1:2"
  },

  "risk_notes": [
    "Earnings in 2 weeks - position size accordingly",
    "Broader market showing weakness"
  ],

  "evidence_points": [
    "1D: Price consolidating near highs with decreasing volatility",
    "1W: MACD crossed bullish 3 days ago",
    "1M: Clear uptrend with higher highs/higher lows",
    "1Y: Breaking out of 6-month base"
  ],

  "decision_trace": [
    "1. Observed: Bullish structure on 1M and 1Y timeframes",
    "2. Observed: 1D showing consolidation (potential bull flag)",
    "3. Confirmed: RSI not overbought on any timeframe",
    "4. Risk check: Stop placement gives acceptable 2.0% risk",
    "5. Decision: WAIT for clearer signal"
  ],

  "evidence_map": [
    {
      "claim": "Uptrend intact",
      "sources": ["1M_trend_structure", "1Y_trend_structure"],
      "evidence": [
        {"source": "1M_chart", "observation": "Higher highs pattern"},
        {"source": "1Y_chart", "observation": "Breaking 6-month base"}
      ]
    }
  ]
}
```

### Agent B: Senior Trader Validator

**Role:** "Senior Trader and Risk Manager with 30+ years of experience. Survived multiple market cycles, crashes, and black swan events."

**Input:** Expert's analysis + original vision analyses

**6 validation checks:**

| Check | What it validates |
|-------|-------------------|
| Logical Consistency | Does evidence actually support the conclusion? |
| Risk Assessment | Is stop loss reasonable? Is position sizing addressed? |
| Timeframe Alignment | Do all 4 timeframes agree, or are conflicts acknowledged? |
| Missed Signals | Did the expert overlook important patterns or risks? |
| Bias Detection | Is there cherry-picking or confirmation bias? |
| Market Context | Is broader market (SPY/QQQ) direction considered? |

**Output structure:**

```json
{
  "status": "REVISE",

  "validation_checks": {
    "logical_consistency": {"passed": true, "notes": "Evidence supports conclusion"},
    "risk_assessment": {"passed": false, "notes": "No position sizing mentioned"},
    "timeframe_alignment": {"passed": true, "notes": "All aligned bullish"},
    "missed_signals": {"passed": false, "notes": "1D RSI divergence not addressed"},
    "bias_detection": {"passed": true, "notes": "Balanced analysis"},
    "market_context": {"passed": false, "notes": "SPY trend not considered"}
  },

  "issues_found": [
    "1D RSI showing bearish divergence was not mentioned",
    "No consideration of broader market direction"
  ],

  "requested_changes": [
    "Address the RSI divergence on 1D timeframe",
    "Include SPY trend context in risk notes"
  ],

  "risk_flags": ["Earnings event within trade timeframe"],

  "confidence_adjustment": {
    "original": 0.78,
    "adjusted": 0.65,
    "reason": "Unaddressed divergence and missing market context"
  },

  "final_amendments": ["Reduce position size by 25% due to upcoming earnings"]
}
```

### The Revision Loop

```
Cycle 1:
  Expert produces analysis
  Validator reviews
    -> APPROVE? Done. Return results.
    -> REVISE?  Collect feedback, continue to cycle 2.

Cycle 2:
  Expert re-analyzes WITH validator's feedback injected into prompt
  Validator reviews again
    -> APPROVE? Done.
    -> REVISE?  Continue to cycle 3.

Cycle 3 (max):
  Expert re-analyzes with latest feedback
  Validator reviews
    -> APPROVE or REVISE: Either way, return results.
    -> If still REVISE: append warning "Validation incomplete"
```

**Max revision cycles = 2** (configurable). So total possible cycles = 3 (initial + 2 revisions).

**How feedback is injected:**

When the validator returns REVISE, the orchestrator serializes the feedback:
```json
{
  "issues": ["1D RSI divergence not addressed"],
  "changes_requested": ["Address RSI divergence on 1D"],
  "risk_flags": ["Earnings within timeframe"]
}
```

This is passed to the expert's next call as `validator_feedback` and appended to the user prompt under the header:
```
--- IMPORTANT: Senior Trader Feedback (address all points) ---
```

**Real example from AAPL run:**
- Cycle 1: Expert said BUY (0.75) → Validator said REVISE (risk issues)
- Cycle 2: Expert revised to WAIT (0.65) → Validator said REVISE (missing context)
- Cycle 3: Expert revised to WAIT (0.55) → Validator said APPROVE (with amendments)

All 3 versions are saved as `expert_analysis_v1.json`, `v2.json`, `v3.json` for audit trail.

---

## 8. How the Frontend Works

**Tech stack:** React 19 + TypeScript + Vite + TailwindCSS + React Query + React Router

### Page flow

```
/ (HomePage)
  |-- User enters ticker, clicks "Run Scout"
  |-- POST /api/scout → gets job_id
  |-- Navigate to /job/{job_id}
  v
/job/{job_id} (JobStatusPage)
  |-- Polls GET /api/status/{job_id} every 2 seconds
  |-- Displays progress bar + step indicators + live logs
  |-- When status == "completed" → auto-redirect
  v
/results/{job_id} (ResultsPage)
  |-- Fetches GET /api/result/{job_id}
  |-- Displays full report
```

### Key UI components

| Component | What it shows |
|-----------|---------------|
| `TickerInput` | Text input + "Include research" checkbox + Run button |
| `ProgressTracker` | 5-step progress (checkmarks, pulsing current step, progress bar, live log feed) |
| `ChartGallery` | 2x2 grid of chart screenshots with trend/indicator summary overlays |
| `TradeRecommendation` | Large BUY/SELL/WAIT badge, confidence bar, entry/stop/target prices, evidence points, decision trace, risk notes |
| `ValidationBadge` | APPROVED/REVISE badge, 6 validation check results, confidence adjustment |
| `EvidenceMap` | Claims linked to chart sources and observations |
| `Disclaimer` | Legal disclaimer (always visible on home + results) |

### Polling mechanism (React Query)

```typescript
const { data: status } = useQuery({
  queryKey: ['jobStatus', jobId],
  queryFn: () => getJobStatus(jobId),
  refetchInterval: (query) => {
    const data = query.state.data;
    if (data?.status === 'completed' || data?.status === 'failed')
      return false;  // stop polling
    return 2000;     // poll every 2s
  },
});
```

### Vite proxy

The frontend dev server proxies `/api` requests to the backend:
```typescript
// vite.config.ts
server: {
  proxy: {
    '/api': { target: 'http://localhost:8000', changeOrigin: true }
  }
}
```

This means the React app calls `/api/scout` and Vite forwards it to `http://localhost:8000/api/scout`. No CORS issues in development.

---

## 9. Artifact Storage & Audit Trail

**Code:** `app/storage/artifacts.py`

Every job creates a directory tree on disk:

```
artifacts/
└── b475bf67-bad6-4f0c-8bfc-1255b9076bdc/
    ├── screenshots/
    │   ├── b475bf67_NVDA_1D.png      (1920x1080 chart)
    │   ├── b475bf67_NVDA_1W.png
    │   ├── b475bf67_NVDA_1M.png
    │   └── b475bf67_NVDA_1Y.png
    ├── json/
    │   ├── vision_1D.json            (GPT-4o analysis per timeframe)
    │   ├── vision_1W.json
    │   ├── vision_1M.json
    │   ├── vision_1Y.json
    │   ├── research.json             (web research results)
    │   ├── expert_analysis_v1.json   (first expert attempt)
    │   ├── expert_analysis_v2.json   (revision, if any)
    │   ├── validator_review_v1.json  (first validation)
    │   ├── validator_review_v2.json  (second validation, if any)
    │   └── final_result.json         (complete result blob)
    └── logs/
        └── job.log                   (timestamped log entries)
```

**On failure**, additional files are saved:
```
    └── logs/
        ├── failure_screenshot.png    (browser state at failure)
        ├── page_dump.html            (full page HTML)
        └── error.txt                 (exception details)
```

This audit trail means you can always go back and see:
- Exactly what chart the model saw (the PNG)
- Exactly what the model extracted (vision JSON)
- How the expert's recommendation evolved across revision cycles
- Why the validator approved or rejected each version

---

## 10. Data Models (Pydantic Schemas)

**Code:** `app/models/schemas.py`

The schema hierarchy, simplified:

```
VisionAnalysis
  ├── Trend (direction, structure, strength)
  ├── KeyLevels (support[], resistance[])
  ├── Indicators
  │   ├── RSIIndicator (value, condition, divergence)
  │   └── MACDIndicator (histogram, signal_cross, divergence)
  ├── patterns[]
  ├── observations[]
  └── confidence (0.0 - 1.0)

ExpertAnalysis
  ├── recommendation (BUY | SELL | WAIT)
  ├── confidence + rationale
  ├── EntryPlan (trigger, price, type)
  ├── StopLoss (price, rationale, risk_percent)
  ├── TakeProfit (target_1, target_2, risk_reward)
  ├── risk_notes[]
  ├── evidence_points[]
  ├── decision_trace[]
  └── evidence_map[] (claim → sources → observations)

ValidatorReview
  ├── status (APPROVE | REVISE)
  ├── ValidationChecks (6 checks, each with passed + notes)
  ├── issues_found[]
  ├── requested_changes[]
  ├── risk_flags[]
  ├── ConfidenceAdjustment (original, adjusted, reason)
  └── final_amendments[]

ScoutResult (final output)
  ├── job_id, ticker, status
  ├── screenshots (timeframe → URL map)
  ├── vision_analyses[] (4 VisionAnalysis objects)
  ├── research (ResearchResult or null)
  ├── expert_analysis (ExpertAnalysis)
  ├── validator_review (ValidatorReview)
  ├── revision_history[] (array of cycle summaries)
  ├── final_recommendation, final_confidence
  ├── chart_source, timestamps
  └── disclaimer
```

All models use `Field(default_factory=...)` so missing fields get safe defaults rather than crashing.

---

## 11. API Reference

| Method | Endpoint | Purpose | Response |
|--------|----------|---------|----------|
| POST | `/api/scout?ticker=AAPL&include_research=true` | Start new job | `{job_id, status, ticker}` |
| GET | `/api/status/{job_id}` | Poll job progress | `{job_id, status, progress, logs}` |
| GET | `/api/result/{job_id}` | Get completed result | Full `ScoutResult` JSON |
| GET | `/api/jobs` | List all jobs | `[{job_id, ticker, status, percent}]` |
| GET | `/api/health` | Health check | `{status, timestamp, chart_source}` |
| GET | `/api/artifacts/{job_id}/screenshots/{file}` | Serve screenshot PNG | Binary PNG |
| GET | `/api/artifacts/{job_id}/json/{file}` | Serve JSON artifact | JSON file |

### Status values

| Status | Meaning |
|--------|---------|
| `queued` | Job created, waiting to start |
| `running` | Pipeline actively executing |
| `completed` | All steps finished, result available |
| `failed` | Pipeline error, check logs |

### Progress steps (in order)

```
chart_capture → vision_analysis → research → expert_analysis → validation
     0%              20%             40%           60%             80-100%
```

---

## 12. Configuration & Environment

**Backend reads from `.env`** (in project root or `backend/` directory):

| Variable | Default | Purpose |
|----------|---------|---------|
| `OPENAI_API_KEY` | required | GPT-4o vision + agents |
| `OPENAI_MODEL` | `gpt-4o` | Model for all LLM calls |
| `TAVILY_API_KEY` | optional | Web research (preferred) |
| `SERPAPI_API_KEY` | optional | Web research (fallback) |
| `HEADLESS_MODE` | `true` | Run browser without UI |
| `BROWSER_TIMEOUT` | `30000` | Page load timeout (ms) |
| `CHART_SOURCE` | `tradingview` | Primary chart website |
| `FALLBACK_CHART_SOURCE` | `yahoo` | Fallback chart website |
| `MAX_REVISION_CYCLES` | `2` | Max expert→validator loops |
| `ENABLE_RESEARCH` | `true` | Toggle research module |
| `ARTIFACTS_DIR` | `./artifacts` | Where to store job files |
| `CORS_ORIGINS` | localhost ports | Allowed frontend origins |

The `Settings` class in `config.py` uses `pydantic-settings` with `extra="ignore"` so unrelated env vars (like `SEC_API_KEY`) don't cause errors.

---

## 13. Testing Strategy

**Test files:** `backend/tests/`

| Test File | What it tests | Count |
|-----------|---------------|-------|
| `test_vision.py` | Vision schema validation, defaults, serialization, enum coverage | 4 |
| `test_agents.py` | Expert/Validator schema, approve/revise flows, revision cycle limits | 5 |
| `test_api.py` | All API endpoints (health, scout, status, result, jobs list) | 8 |
| `test_automation.py` | Artifact storage (save/load/failure), chart capture init, live browser tests | 9 |
| **Total** | | **26** |

### How to run

```bash
cd backend

# Unit + integration tests (no browser needed)
pytest tests/ -v

# Include live browser automation tests
RUN_BROWSER_TESTS=1 pytest tests/ -v
```

### What the tests verify

- **Schema tests:** Pydantic models accept valid data, reject invalid data, handle missing fields gracefully
- **Agent logic tests:** Mock the LLM calls, verify the orchestrator stops at APPROVE, enforces max cycles, adds warning when validation incomplete
- **API tests:** Use FastAPI's `TestClient` (no server needed), verify HTTP status codes, response shapes, job lifecycle
- **Artifact tests:** Use temp directories, verify file creation, content round-trips, failure artifact saving
- **Browser tests:** Actually open Chromium, navigate to TradingView/Yahoo, take screenshot, verify it's a valid PNG

---

## 14. Key Design Decisions

### Why browser automation instead of APIs?

Market data APIs (Alpha Vantage, Polygon) give raw OHLCV numbers. This project uses GPT-4o *vision* — the model looks at the chart image the same way a human trader would. This means:
- The model sees the actual rendered indicators (EMAs, RSI, MACD) as drawn by the charting platform
- It can identify visual patterns (head-and-shoulders, flags, channels) that are hard to detect programmatically
- No need to implement indicator calculation logic — the charting site does it

The tradeoff is fragility: if TradingView changes their HTML, selectors break. The 3-source fallback chain mitigates this.

### Why two agents instead of one?

A single LLM call can produce a trade recommendation, but it may contain:
- Confirmation bias (cherry-picking bullish signals)
- Logical inconsistencies (evidence contradicting the conclusion)
- Missing risk factors

The validator agent acts as a second pair of eyes with an explicitly adversarial role. The revision loop forces the expert to address criticisms, producing a more robust final output.

### Why evidence maps instead of chain-of-thought?

The requirement doc specifies "Do NOT expose raw chain-of-thought internally." Instead, the output provides:
- **Evidence points:** Factual observations from charts (auditable)
- **Decision trace:** Numbered logic steps (reproducible)
- **Evidence map:** Machine-readable links between claims and supporting data

This makes the reasoning transparent and auditable without leaking internal model reasoning.

### Why in-memory job storage?

For simplicity. The `jobs` dict in `scout.py` holds all job state. This means:
- Jobs are lost on server restart
- No persistence between sessions
- Sufficient for a demo/educational tool

For production, you'd swap this for Redis or a database. The artifact files on disk do persist, so the analysis data survives restarts even if the job metadata doesn't.

### Why sequential (not parallel) chart captures?

The 4 timeframe screenshots are captured sequentially in a single browser context. This avoids:
- Opening 4 browser instances simultaneously (memory heavy)
- Rate-limiting by charting sites
- Cookie/session conflicts between pages

The ~30-40s capture time is acceptable for an async background job.
