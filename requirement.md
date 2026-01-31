# Stock Market Opportunity Scout — Requirements Document

## 0) Project Goal

Build a **real-time stock scouting application** that identifies **buying/selling opportunities** for any given ticker using:

- **Python backend** (FastAPI)
- **React frontend** (TypeScript)
- **Browser automation** (NOT market data APIs) to capture live charts with indicators
- **Vision models** (OpenAI GPT-4o) to analyze chart snapshots across **4 timeframes**
- **Multi-agent trading pipeline**:
  - **Expert Trader Agent**: Produces detailed analysis with evidence-backed reasoning
  - **Senior Trader Validation Agent**: Reviews, approves, or requests revisions
- **Web search** for news/research grounding (SerpAPI or Tavily)

**Critical Constraint**: Do **NOT** use OHLCV APIs (Alpha Vantage, Polygon, Yahoo Finance API, etc.) as the primary data source. Use browser automation to render charts visually and capture screenshots.

---

## 1) Development Instructions for Claude Code

### 1.1 Virtual Environment
```bash
# MUST use this environment for all Python work
source ~/.virtualenvs/lang_p1/bin/activate

# Verify activation
which python
# Expected: /home/user/.virtualenvs/lang_p1/bin/python
```

### 1.2 Deliverables
Claude Code must produce:
1. A **fully running end-to-end application** (backend + frontend)
2. **Repeatable local setup** (`pip install` → run → works)
3. **Thorough automated tests** including browser automation tests
4. Clear demo flow: enter ticker → capture 4 charts → analysis → validation → final recommendation

### 1.3 Definition of Done
The project is **complete only if**:
- [ ] `pip install -r requirements.txt` succeeds in the venv
- [ ] Backend starts and responds to `/api/scout`
- [ ] Frontend renders and displays screenshots + final report
- [ ] Test suite passes locally (unit + integration + browser automation)
- [ ] At least 2 different tickers tested end-to-end (e.g., AAPL, NVDA)

**Do NOT claim "it works" until all tests pass and you have verified the full pipeline.**

---

## 2) Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              FRONTEND (React)                                │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌───────────────────┐  │
│  │   Ticker    │  │   Job       │  │   Chart     │  │  Final Report     │  │
│  │   Input     │  │   Progress  │  │   Gallery   │  │  BUY/SELL/WAIT    │  │
│  └─────────────┘  └─────────────┘  └─────────────┘  └───────────────────┘  │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │ REST API
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                            BACKEND (FastAPI)                                 │
│                                                                              │
│  ┌────────────────────────────────────────────────────────────────────────┐ │
│  │  API Layer                                                              │ │
│  │  POST /api/scout?ticker=AAPL  →  returns {job_id}                      │ │
│  │  GET  /api/status/{job_id}    →  returns progress + state              │ │
│  │  GET  /api/result/{job_id}    →  returns final report + artifacts      │ │
│  └────────────────────────────────────────────────────────────────────────┘ │
│                                      │                                       │
│  ┌────────────────────────────────────────────────────────────────────────┐ │
│  │  Background Job Pipeline                                                │ │
│  │                                                                         │ │
│  │  ┌──────────────┐   ┌──────────────┐   ┌──────────────┐               │ │
│  │  │ 1. Chart     │   │ 2. Vision    │   │ 3. Research  │               │ │
│  │  │    Capture   │──▶│    Analysis  │──▶│    (optional)│               │ │
│  │  │  (Playwright)│   │  (GPT-4o)    │   │  (SerpAPI)   │               │ │
│  │  └──────────────┘   └──────────────┘   └──────────────┘               │ │
│  │                                               │                         │ │
│  │                                               ▼                         │ │
│  │  ┌─────────────────────────────────────────────────────────────────┐  │ │
│  │  │              Multi-Agent Analysis System                         │  │ │
│  │  │                                                                  │  │ │
│  │  │   ┌─────────────────────┐         ┌─────────────────────┐      │  │ │
│  │  │   │  EXPERT TRADER      │ ──────▶ │  VALIDATION AGENT   │      │  │ │
│  │  │   │  AGENT              │ ◀────── │  (Senior Trader)    │      │  │ │
│  │  │   │                     │         │                     │      │  │ │
│  │  │   │  • Chart Analysis   │ feedback│  • Review Analysis  │      │  │ │
│  │  │   │  • Evidence Points  │  loop   │  • Validate Logic   │      │  │ │
│  │  │   │  • Trade Plan       │ (max 2) │  • APPROVE/REVISE   │      │  │ │
│  │  │   └─────────────────────┘         └─────────────────────┘      │  │ │
│  │  └─────────────────────────────────────────────────────────────────┘  │ │
│  └────────────────────────────────────────────────────────────────────────┘ │
│                                                                              │
│  ┌────────────────────────────────────────────────────────────────────────┐ │
│  │  Artifact Storage: ./artifacts/{job_id}/                               │ │
│  │    ├── screenshots/  (4 timeframe PNGs)                                │ │
│  │    ├── json/         (vision analysis, agent outputs)                  │ │
│  │    └── logs/         (automation logs, errors)                         │ │
│  └────────────────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 3) Data Acquisition: Browser Automation

### 3.1 Core Principle
- **NO OHLCV APIs** — fetch chart views by:
  1. Navigating to a public charting website
  2. Entering the ticker symbol
  3. Selecting the timeframe
  4. Applying technical indicators
  5. Taking a high-resolution screenshot

### 3.2 Chart Sources (in order of preference)

| Source | URL | Notes |
|--------|-----|-------|
| TradingView | tradingview.com | Best indicators, may need careful automation |
| Yahoo Finance | finance.yahoo.com | Reliable, simpler charts |
| Finviz | finviz.com | Good for quick snapshots |
| Investing.com | investing.com | Alternative fallback |

**Requirement**: Implement fallback — if primary source fails, try secondary source automatically.

### 3.3 Browser Automation Tooling
- **Primary**: Playwright (Python)
- **Mode**: Headless by default (configurable via `.env`)
- **On failure, MUST save**:
  - Screenshot at point of failure
  - HTML dump of page
  - Console logs
  - Error traceback

### 3.4 Timeframes (4 Required)

| Timeframe | Label | Candle Size | Lookback |
|-----------|-------|-------------|----------|
| **1D** | Intraday | 5m or 15m candles | 1-2 trading days |
| **1W** | Weekly View | 1H candles | 5-7 days |
| **1M** | Monthly View | Daily candles | ~30 days |
| **1Y** | Yearly View | Weekly candles | 12 months |

Timeframes must be **configurable** in `config.py`.

### 3.5 Technical Indicators (Minimum Required)

Each chart screenshot **MUST** display these indicators:

| Category | Indicators |
|----------|------------|
| **Moving Averages** | EMA 9, EMA 20, EMA 50 (or SMA if EMA unavailable) |
| **Momentum** | RSI (14) |
| **Trend** | MACD (12, 26, 9) |
| **Volume** | Volume bars (if available) |

If the charting site cannot display all indicators simultaneously:
- Take multiple screenshots per timeframe, OR
- Prioritize: MAs on main chart, RSI/MACD in subpanels

### 3.6 Screenshot Specifications
- **Resolution**: Minimum 1920x1080
- **Format**: PNG (lossless)
- **Content**: Crop to chart area, remove ads/sidebars where possible
- **Naming**: `{job_id}_{ticker}_{timeframe}.png`

---

## 4) Vision-Based Analysis

### 4.1 Vision Model
- **Model**: OpenAI GPT-4o (vision-capable)
- **Input**: Screenshot image (base64 encoded)
- **Output**: Structured JSON analysis

### 4.2 Per-Timeframe Output Schema

```json
{
  "timeframe": "1D",
  "timestamp": "2024-01-15T10:30:00Z",
  "trend": {
    "direction": "BULLISH | BEARISH | SIDEWAYS",
    "structure": "Higher highs/higher lows | Lower highs/lower lows | Range-bound",
    "strength": "STRONG | MODERATE | WEAK"
  },
  "key_levels": {
    "support": [185.50, 182.00, 178.25],
    "resistance": [190.00, 195.50, 200.00]
  },
  "indicators": {
    "ema_alignment": "BULLISH | BEARISH | MIXED",
    "ema_9": "above | below price",
    "ema_20": "above | below price", 
    "ema_50": "above | below price",
    "rsi": {
      "value": 65,
      "condition": "NEUTRAL | OVERBOUGHT | OVERSOLD",
      "divergence": "NONE | BULLISH | BEARISH"
    },
    "macd": {
      "histogram": "POSITIVE | NEGATIVE",
      "signal_cross": "BULLISH | BEARISH | NONE",
      "divergence": "NONE | BULLISH | BEARISH"
    },
    "volume": "ABOVE_AVERAGE | BELOW_AVERAGE | AVERAGE"
  },
  "patterns": ["bull flag", "breakout attempt", "consolidation"],
  "observations": [
    "Price testing resistance at 190",
    "RSI showing bullish divergence on recent pullback",
    "Volume increasing on up days"
  ],
  "confidence": 0.75
}
```

### 4.3 Evidence-Based Reasoning (CRITICAL REQUIREMENT)

**Do NOT expose raw chain-of-thought internally.**

Instead, provide **auditable, evidence-backed reasoning**:

1. **Evidence Points**: Bullet list of factual observations from charts
2. **Decision Trace**: Concise numbered steps showing logic flow
3. **Evidence Map**: Machine-readable links between claims and supporting evidence

Example Evidence Map:
```json
{
  "claim": "Bullish momentum building",
  "evidence": [
    {"source": "1D_chart", "observation": "RSI rising from 45 to 62"},
    {"source": "1W_chart", "observation": "MACD histogram turning positive"},
    {"source": "1M_chart", "observation": "Price above all major EMAs"}
  ]
}
```

This is **non-negotiable**: final output must be auditable without revealing hidden internal reasoning.

---

## 5) Multi-Agent Trading Pipeline

### 5.1 Agent Roles

#### Agent A: Expert Trader Agent

**Role**: Analyze all timeframes and produce a comprehensive trade plan.

**System Prompt**:
```
You are an Expert Technical Trader with 20+ years of experience.
You specialize in multi-timeframe analysis combining technical and fundamental factors.

TASK: Analyze the provided chart analyses (4 timeframes) and research data to produce a trade recommendation.

REQUIREMENTS:
1. Base ALL conclusions on observable evidence from the charts
2. Provide specific price levels (not vague statements)
3. Consider alignment/conflict across timeframes
4. Assess risk explicitly
5. Output in the EXACT JSON schema provided

DO NOT:
- Make claims without supporting evidence
- Ignore conflicting signals across timeframes
- Provide vague recommendations like "monitor the stock"
```

**Output Schema**:
```json
{
  "recommendation": "BUY | SELL | WAIT",
  "confidence": 0.78,
  "confidence_rationale": "Strong alignment across 3/4 timeframes",
  
  "time_of_trade": "Next session open" | "On break above $190" | "After pullback to $185",
  "trade_timeframe": "INTRADAY | SWING | POSITION",
  "setup_type": "BREAKOUT | PULLBACK | REVERSAL | CONTINUATION",
  
  "entry_plan": {
    "trigger": "Break and close above $190 with volume",
    "entry_price": 190.50,
    "entry_type": "LIMIT | MARKET | STOP"
  },
  
  "stop_loss": {
    "price": 185.00,
    "rationale": "Below EMA 50 and recent swing low",
    "risk_percent": 2.9
  },
  
  "take_profit": {
    "target_1": {"price": 198.00, "rationale": "Previous resistance zone"},
    "target_2": {"price": 205.00, "rationale": "Measured move target"},
    "risk_reward": "1:2.6"
  },
  
  "risk_notes": [
    "Earnings in 2 weeks - position size accordingly",
    "Broader market showing weakness",
    "Gap risk if holding overnight"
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
    "4. Risk check: Stop placement gives acceptable 2.9% risk",
    "5. Decision: BUY on breakout above consolidation"
  ],
  
  "evidence_map": [
    {
      "claim": "Uptrend intact",
      "sources": ["1M_trend_structure", "1Y_trend_structure"]
    },
    {
      "claim": "Momentum supportive",
      "sources": ["1W_macd_cross", "1D_rsi_neutral"]
    }
  ]
}
```

#### Agent B: Senior Trader Validation Agent

**Role**: Review Expert's analysis for logical consistency and risk assessment.

**System Prompt**:
```
You are a Senior Trader and Risk Manager with 30+ years of experience.
You have survived multiple market cycles, crashes, and black swan events.

TASK: Validate the Expert Trader's analysis and recommendation.

REVIEW CRITERIA:
1. Logical Consistency: Does evidence support conclusions?
2. Risk Assessment: Is stop loss appropriate? Position sizing mentioned?
3. Timeframe Alignment: Do timeframes agree or conflict?
4. Missing Signals: Did Expert miss important patterns or risks?
5. Bias Detection: Is there cherry-picking or confirmation bias?
6. Market Context: Is broader market considered?

OUTPUT: Either APPROVE (with optional minor amendments) or REVISE (with specific feedback).
```

**Output Schema**:
```json
{
  "status": "APPROVE | REVISE",
  
  "validation_checks": {
    "logical_consistency": {"pass": true, "notes": "Evidence supports conclusion"},
    "risk_assessment": {"pass": true, "notes": "Stop loss well-placed"},
    "timeframe_alignment": {"pass": false, "notes": "1D bearish divergence not addressed"},
    "missed_signals": {"pass": true, "notes": "None identified"},
    "bias_detection": {"pass": true, "notes": "Balanced analysis"},
    "market_context": {"pass": false, "notes": "SPY trend not considered"}
  },
  
  "issues_found": [
    "1D RSI showing bearish divergence was not mentioned",
    "No consideration of broader market (SPY/QQQ) direction"
  ],
  
  "requested_changes": [
    "Address the RSI divergence on 1D timeframe",
    "Include SPY trend context in risk notes"
  ],
  
  "risk_flags": [
    "Earnings event within trade timeframe"
  ],
  
  "confidence_adjustment": {
    "original": 0.78,
    "adjusted": 0.70,
    "reason": "Unaddressed divergence reduces confidence"
  },
  
  "final_amendments": [
    "Reduce position size by 25% due to upcoming earnings"
  ]
}
```

### 5.2 Iteration Loop

```
Expert Analysis
      │
      ▼
Validator Review
      │
      ├── APPROVE ──► Final Output
      │
      └── REVISE
            │
            ▼
      Expert Re-analyzes (with feedback)
            │
            ▼
      Validator Review (attempt 2)
            │
            ├── APPROVE ──► Final Output
            │
            └── REVISE
                  │
                  ▼
            Expert Re-analyzes (attempt 3)
                  │
                  ▼
            Validator Review (attempt 3)
                  │
                  └──► Final Output (with disclaimer: "Validation incomplete")
```

**Max Revision Cycles**: 2 (configurable in `config.py`)

**All versions stored** in `./artifacts/{job_id}/json/` for audit trail.

---

## 6) Web Research Module (Optional but Recommended)

### 6.1 Purpose
Augment chart-only analysis with:
- Recent news and headlines
- Earnings/events calendar
- Analyst sentiment
- Sector/macro context

### 6.2 Search Queries
```python
search_queries = [
    "{ticker} stock news today",
    "{ticker} technical analysis",
    "{ticker} earnings",
    "{company_name} latest news",
    "{ticker} analyst rating"
]
```

### 6.3 Output Schema
```json
{
  "ticker": "AAPL",
  "search_timestamp": "2024-01-15T10:30:00Z",
  "headlines": [
    {"title": "Apple announces new product event", "date": "2024-01-14", "source": "Reuters"},
    {"title": "AAPL upgraded by Morgan Stanley", "date": "2024-01-13", "source": "MarketWatch"}
  ],
  "themes": ["product launch", "analyst upgrade", "strong earnings"],
  "event_risk": {
    "next_earnings": "2024-02-01",
    "upcoming_events": ["Product event Jan 20"]
  },
  "sentiment_summary": "Generally bullish with focus on upcoming product announcements",
  "sources": ["Reuters", "MarketWatch", "Seeking Alpha"],
  "disclaimer": "Research summary may be incomplete. Verify with primary sources."
}
```

### 6.4 Integration
- Research is **optional** — toggle via config/API parameter
- Passed to Expert Agent as additional context
- Must include timestamps and source citations

---

## 7) Backend Specifications (Python/FastAPI)

### 7.1 API Endpoints

```python
# Main endpoints

@app.post("/api/scout")
async def start_scout(ticker: str, include_research: bool = True) -> dict:
    """
    Start a new scouting job.
    Returns: {"job_id": "uuid", "status": "queued"}
    """
    pass

@app.get("/api/status/{job_id}")
async def get_status(job_id: str) -> dict:
    """
    Get job progress.
    Returns: {
        "job_id": "uuid",
        "status": "queued | running | completed | failed",
        "progress": {
            "current_step": "chart_capture",
            "steps_completed": ["chart_capture", "vision_analysis"],
            "steps_remaining": ["research", "expert_analysis", "validation"],
            "percent": 40
        },
        "logs": ["Captured 1D chart", "Captured 1W chart", ...]
    }
    """
    pass

@app.get("/api/result/{job_id}")
async def get_result(job_id: str) -> dict:
    """
    Get final result (only available when status=completed).
    Returns full report with all artifacts.
    """
    pass

@app.get("/api/health")
async def health_check() -> dict:
    """Health check endpoint."""
    return {"status": "healthy", "timestamp": datetime.utcnow()}
```

### 7.2 Project Structure

```
stock-scout/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                 # FastAPI entry point
│   │   ├── config.py               # All configuration
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   └── schemas.py          # Pydantic models
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   ├── automation/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── chart_capture.py    # Playwright automation
│   │   │   │   └── selectors.py        # Site-specific selectors
│   │   │   ├── vision/
│   │   │   │   ├── __init__.py
│   │   │   │   └── analyzer.py         # GPT-4o vision calls
│   │   │   ├── research/
│   │   │   │   ├── __init__.py
│   │   │   │   └── searcher.py         # SerpAPI/Tavily
│   │   │   └── agents/
│   │   │       ├── __init__.py
│   │   │       ├── expert.py           # Expert Trader Agent
│   │   │       ├── validator.py        # Senior Validator Agent
│   │   │       └── orchestrator.py     # Agent loop manager
│   │   ├── routers/
│   │   │   ├── __init__.py
│   │   │   └── scout.py            # API routes
│   │   ├── storage/
│   │   │   ├── __init__.py
│   │   │   └── artifacts.py        # Artifact management
│   │   └── utils/
│   │       ├── __init__.py
│   │       └── helpers.py
│   ├── tests/
│   │   ├── __init__.py
│   │   ├── test_automation.py      # Browser automation tests
│   │   ├── test_vision.py          # Vision parsing tests
│   │   ├── test_agents.py          # Agent output tests
│   │   └── test_api.py             # API integration tests
│   ├── requirements.txt
│   └── pytest.ini
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── hooks/
│   │   ├── services/
│   │   ├── types/
│   │   ├── App.tsx
│   │   └── main.tsx
│   ├── package.json
│   ├── tsconfig.json
│   └── vite.config.ts
├── artifacts/                      # Created at runtime, gitignored
│   └── {job_id}/
│       ├── screenshots/
│       ├── json/
│       └── logs/
├── .env.example
├── .gitignore
├── README.md
└── requirement.md
```

### 7.3 Background Job Processing

Use **FastAPI BackgroundTasks** (simpler) or **Celery** (if scaling needed):

```python
from fastapi import BackgroundTasks

@app.post("/api/scout")
async def start_scout(
    ticker: str, 
    background_tasks: BackgroundTasks
) -> dict:
    job_id = str(uuid.uuid4())
    background_tasks.add_task(run_scout_pipeline, job_id, ticker)
    return {"job_id": job_id, "status": "queued"}
```

### 7.4 Error Handling & Reliability

- **Timeouts**: 30s for page load, 60s for full chart capture
- **Retries**: 3 attempts per chart source, then fallback
- **Artifact Saving on Failure**:
  ```python
  async def save_failure_artifacts(job_id: str, page, error: Exception):
      """Save debugging artifacts when automation fails."""
      artifacts_dir = f"./artifacts/{job_id}/logs/"
      await page.screenshot(path=f"{artifacts_dir}/failure_screenshot.png")
      html = await page.content()
      with open(f"{artifacts_dir}/page_dump.html", "w") as f:
          f.write(html)
      with open(f"{artifacts_dir}/error.txt", "w") as f:
          f.write(str(error))
  ```

---

## 8) Frontend Specifications (React)

### 8.1 Pages

#### Home / Scout Page (`/`)
- Ticker input field
- "Run Scout" button
- Risk profile selector (optional): Day Trade / Swing / Position
- Job queue/history list

#### Job Status Page (`/job/{job_id}`)
- Real-time progress bar
- Step-by-step status indicators
- Live log feed
- Auto-redirect to results when complete

#### Results Page (`/results/{job_id}`)
- **Chart Gallery**: 4 timeframe screenshots in grid
- **Analysis Cards**: Vision analysis summary per timeframe
- **Expert Report**: Full trade plan display
- **Validation Status**: APPROVED badge or revision history
- **Final Recommendation Card**: Large BUY/SELL/WAIT with confidence meter
- **Download Report** button (JSON export)

### 8.2 UI/UX Requirements

- **Dark Mode** by default (trader preference)
- **Responsive** but optimized for desktop
- **Loading States**: Skeleton loaders during analysis
- **Job Timeline**: Visual representation of pipeline progress
- **Timestamps**: Display capture time for all data
- **Source Attribution**: Show which charting site was used

### 8.3 Key Components

```
src/
├── components/
│   ├── TickerInput.tsx
│   ├── ProgressTracker.tsx
│   ├── ChartGallery.tsx
│   ├── ChartCard.tsx
│   ├── AnalysisSummary.tsx
│   ├── TradeRecommendation.tsx
│   ├── ValidationBadge.tsx
│   ├── EvidenceMap.tsx
│   ├── ConfidenceMeter.tsx
│   └── DownloadButton.tsx
├── pages/
│   ├── HomePage.tsx
│   ├── JobStatusPage.tsx
│   └── ResultsPage.tsx
└── services/
    └── api.ts
```

---

## 9) Configuration & Environment Variables

### 9.1 `.env.example`

```bash
# ===========================================
# REQUIRED API KEYS
# ===========================================

# OpenAI - REQUIRED for vision and agent reasoning
OPENAI_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
OPENAI_MODEL=gpt-4o

# Search API - REQUIRED for research module (choose one)
SERPAPI_API_KEY=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
# OR
TAVILY_API_KEY=tvly-xxxxxxxxxxxxxxxxxxxxxxxx

# ===========================================
# BROWSER AUTOMATION
# ===========================================

HEADLESS_MODE=true
BROWSER_TIMEOUT=30000
CHART_SOURCE=tradingview
FALLBACK_CHART_SOURCE=yahoo

# ===========================================
# BACKEND
# ===========================================

BACKEND_HOST=0.0.0.0
BACKEND_PORT=8000
CORS_ORIGINS=["http://localhost:3000","http://localhost:5173"]

# ===========================================
# FRONTEND
# ===========================================

VITE_API_URL=http://localhost:8000

# ===========================================
# PIPELINE SETTINGS
# ===========================================

MAX_REVISION_CYCLES=2
ENABLE_RESEARCH=true

# ===========================================
# STORAGE
# ===========================================

ARTIFACTS_DIR=./artifacts
```

### 9.2 `config.py`

```python
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # API Keys
    openai_api_key: str
    openai_model: str = "gpt-4o"
    serpapi_api_key: str | None = None
    tavily_api_key: str | None = None
    
    # Browser Automation
    headless_mode: bool = True
    browser_timeout: int = 30000
    chart_source: str = "tradingview"
    fallback_chart_source: str = "yahoo"
    
    # Pipeline
    max_revision_cycles: int = 2
    enable_research: bool = True
    
    # Timeframes (configurable)
    timeframes: list[dict] = [
        {"label": "1D", "candle": "15m", "lookback": "2 days"},
        {"label": "1W", "candle": "1h", "lookback": "7 days"},
        {"label": "1M", "candle": "1d", "lookback": "30 days"},
        {"label": "1Y", "candle": "1w", "lookback": "365 days"},
    ]
    
    # Indicators
    indicators: list[str] = ["EMA9", "EMA20", "EMA50", "RSI14", "MACD"]
    
    class Config:
        env_file = ".env"

settings = Settings()
```

---

## 10) Testing Requirements

### 10.1 Unit Tests

```python
# tests/test_vision.py
def test_vision_json_schema_valid():
    """Verify vision output matches expected schema."""
    pass

def test_vision_parser_handles_missing_fields():
    """Graceful handling of incomplete vision response."""
    pass

# tests/test_agents.py
def test_expert_output_schema():
    """Verify Expert Agent output matches schema."""
    pass

def test_validator_approve_flow():
    """Test APPROVE path."""
    pass

def test_validator_revise_flow():
    """Test REVISE path with feedback."""
    pass

def test_max_revision_cycles():
    """Verify loop stops at max cycles."""
    pass
```

### 10.2 Integration Tests

```python
# tests/test_api.py
@pytest.mark.asyncio
async def test_full_pipeline_aapl():
    """End-to-end test with AAPL."""
    # 1. POST /api/scout?ticker=AAPL
    # 2. Poll /api/status/{job_id} until complete
    # 3. GET /api/result/{job_id}
    # 4. Verify all artifacts exist
    pass

@pytest.mark.asyncio
async def test_full_pipeline_nvda():
    """End-to-end test with NVDA (different sector)."""
    pass
```

### 10.3 Browser Automation Tests (MANDATORY)

```python
# tests/test_automation.py
import pytest
from playwright.async_api import async_playwright

@pytest.mark.asyncio
async def test_chart_capture_tradingview():
    """Test TradingView chart capture."""
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        
        # Navigate to TradingView
        # Enter ticker
        # Set timeframe
        # Apply indicator
        # Take screenshot
        # Verify screenshot exists and is valid PNG
        
        await browser.close()

@pytest.mark.asyncio
async def test_chart_capture_fallback():
    """Test fallback to Yahoo Finance if primary fails."""
    pass

@pytest.mark.asyncio
async def test_failure_artifacts_saved():
    """Verify artifacts are saved on failure."""
    # Intentionally cause failure
    # Verify screenshot, HTML dump, and error log exist
    pass
```

### 10.4 Test Checklist (Run Before Claiming Success)

```bash
# Run all tests
pytest tests/ -v --tb=short

# Expected output:
# tests/test_automation.py::test_chart_capture_tradingview PASSED
# tests/test_automation.py::test_chart_capture_fallback PASSED
# tests/test_automation.py::test_failure_artifacts_saved PASSED
# tests/test_vision.py::test_vision_json_schema_valid PASSED
# tests/test_agents.py::test_expert_output_schema PASSED
# tests/test_agents.py::test_validator_approve_flow PASSED
# tests/test_agents.py::test_validator_revise_flow PASSED
# tests/test_api.py::test_full_pipeline_aapl PASSED
# tests/test_api.py::test_full_pipeline_nvda PASSED
```

---

## 11) Logging & Observability

### 11.1 Per-Job Logging

Each job logs to `./artifacts/{job_id}/logs/job.log`:

```
2024-01-15 10:30:00 | INFO | Job started for ticker: AAPL
2024-01-15 10:30:02 | INFO | Capturing 1D chart from tradingview
2024-01-15 10:30:15 | INFO | 1D chart captured successfully
2024-01-15 10:30:17 | INFO | Capturing 1W chart from tradingview
...
2024-01-15 10:32:00 | INFO | Vision analysis complete for all timeframes
2024-01-15 10:32:05 | INFO | Expert Agent analysis started
2024-01-15 10:32:30 | INFO | Expert Agent analysis complete
2024-01-15 10:32:32 | INFO | Validator review started
2024-01-15 10:32:45 | INFO | Validator: APPROVED
2024-01-15 10:32:46 | INFO | Job completed successfully
```

### 11.2 Frontend Job Timeline

Display progress visually:
```
[✓] Chart Capture    ████████████████████ 100%
[✓] Vision Analysis  ████████████████████ 100%
[✓] Research         ████████████████████ 100%
[►] Expert Analysis  ██████████░░░░░░░░░░  50%
[ ] Validation       ░░░░░░░░░░░░░░░░░░░░   0%
```

---

## 12) Legal / Ethics / Disclaimers

### 12.1 UI Disclaimer (MUST Display)

```
⚠️ DISCLAIMER

This application is for EDUCATIONAL and INFORMATIONAL purposes only.
It does NOT constitute financial, investment, or trading advice.

• Past performance does not guarantee future results
• AI analysis may contain errors or inaccuracies  
• Always do your own research (DYOR)
• Consult a licensed financial advisor
• Trading involves substantial risk of loss

By using this application, you acknowledge these risks and agree that
the creators are not liable for any financial losses.
```

### 12.2 Rate Limiting & Ethics

- Implement **throttling** for chart source requests
- Add **caching** where feasible (same ticker within 5 min)
- Respect **robots.txt** where applicable
- Add user-agent identification

---

## 13) Acceptance Criteria Checklist

Before claiming the application is complete, verify:

- [ ] `source ~/.virtualenvs/lang_p1/bin/activate` works
- [ ] `pip install -r requirements.txt` succeeds
- [ ] Backend starts: `uvicorn app.main:app --reload`
- [ ] Frontend starts: `npm run dev`
- [ ] Browser automation captures 4 timeframe charts reliably
- [ ] Vision model produces valid JSON for each timeframe
- [ ] Expert Trader Agent produces complete trade plan JSON
- [ ] Validation Agent approves or sends revision feedback correctly
- [ ] Revision loop works (max 2 cycles enforced)
- [ ] React UI displays all screenshots, reports, and status updates
- [ ] Research module can be toggled on/off
- [ ] All unit tests pass
- [ ] All integration tests pass
- [ ] All browser automation tests pass
- [ ] Artifacts are saved on failure
- [ ] Full pipeline tested with at least 2 tickers (AAPL, NVDA)
- [ ] Response time < 3 minutes for full analysis

---

## 14) Dependencies

### 14.1 Backend (`requirements.txt`)

```
# Web Framework
fastapi>=0.100.0
uvicorn[standard]>=0.23.0
python-multipart>=0.0.6

# Browser Automation
playwright>=1.40.0

# AI/ML
openai>=1.0.0

# Search (choose one)
google-search-results>=2.4.2
# tavily-python>=0.3.0

# Utilities
python-dotenv>=1.0.0
pydantic>=2.0.0
pydantic-settings>=2.0.0
httpx>=0.25.0
pillow>=10.0.0

# Testing
pytest>=7.4.0
pytest-asyncio>=0.21.0
```

### 14.2 Frontend (`package.json`)

```json
{
  "dependencies": {
    "react": "^18.2.0",
    "react-dom": "^18.2.0",
    "react-router-dom": "^6.20.0",
    "axios": "^1.6.0",
    "@tanstack/react-query": "^5.0.0"
  },
  "devDependencies": {
    "typescript": "^5.3.0",
    "@types/react": "^18.2.0",
    "vite": "^5.0.0",
    "tailwindcss": "^3.4.0",
    "autoprefixer": "^10.4.0",
    "postcss": "^8.4.0"
  }
}
```

---

## 15) Quick Start Commands

```bash
# 1. Activate virtual environment
source ~/.virtualenvs/lang_p1/bin/activate

# 2. Install backend dependencies
cd backend
pip install -r requirements.txt
playwright install chromium

# 3. Configure environment
cp .env.example .env
# Edit .env with your API keys

# 4. Start backend
uvicorn app.main:app --reload --port 8000

# 5. In new terminal, start frontend
cd frontend
npm install
npm run dev

# 6. Run tests
cd backend
pytest tests/ -v
```

---

## 16) Notes to Claude Code (EXPLICIT INSTRUCTIONS)

1. **Virtual Environment**: Always use `source ~/.virtualenvs/lang_p1/bin/activate`

2. **No OHLCV APIs**: Do NOT use Alpha Vantage, Polygon, Yahoo Finance API, or any market data API. Use browser automation ONLY.

3. **Browser Automation**: Use Playwright. Implement robust selectors, retries (3x), and fallback to secondary chart source.

4. **Failure Artifacts**: ALWAYS save screenshot, HTML dump, and error log when automation fails.

5. **Evidence-Based Reasoning**: Produce auditable evidence maps and decision traces. Do NOT expose internal chain-of-thought verbatim.

6. **Testing**: Run ALL tests (unit, integration, browser automation) yourself before telling me the app is working.

7. **Two Tickers Minimum**: Test with AAPL and NVDA (or similar) to verify different scenarios.

8. **Max Revision Cycles**: Enforce the 2-cycle limit for agent loop.

9. **Timestamps**: Include capture timestamps on all data.

10. **Do NOT Claim Success Until**:
    - All tests pass
    - Full pipeline works for 2+ tickers
    - UI displays results correctly
    - Artifacts are saved properly

---

*End of Requirements Document*