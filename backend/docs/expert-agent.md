# Expert Trader Agent

> **File:** `app/services/agents/expert.py`
> **Purpose:** Produces detailed trade recommendations with evidence-backed reasoning. Combines multi-timeframe vision analysis with research data to output a comprehensive `ExpertAnalysis` including a mandatory 11-item technical checklist.
> **Dependencies:** `openai.AsyncOpenAI`, `json`, `app.config.settings`, `app.models.schemas.ExpertAnalysis`, `app.models.schemas.VisionAnalysis`, `app.models.schemas.ResearchResult`

---

## System Prompt (EXPERT_SYSTEM_PROMPT)

The system prompt defines the Expert's persona and requirements:

**Persona:** Expert Technical Trader with 20+ years of experience specializing in multi-timeframe analysis.

**Core requirements:**
1. Base ALL conclusions on observable evidence from the charts
2. Provide specific price levels (not vague statements)
3. Consider alignment/conflict across timeframes
4. Assess risk explicitly
5. Complete the mandatory 11-item technical checklist
6. Output in the exact JSON schema

**Prohibited actions:**
- Making claims without supporting evidence
- Ignoring conflicting signals across timeframes
- Providing vague recommendations like "monitor the stock"
- Leaving any checklist item empty or with boilerplate text

---

## Mandatory 11-Item Technical Checklist

Each item must have a substantive `finding` and a `data_source` indicating where the data came from.

### 1. Trend Structure
**What to analyze:** Higher highs/higher lows (uptrend) or lower highs/lower lows (downtrend). Identify the dominant structure on each timeframe.

**Good finding:** `"Confirmed uptrend: 1D shows higher highs (189→192), 1W shows higher lows (180→185)"`
**Bad finding:** `"Trend is up"` (too vague)

### 2. Market Structure
**What to analyze:** Recent swing highs/lows, break of structure (BOS), change of character (CHoCH). Is the current structure intact or breaking down?

**Good finding:** `"Structure intact. No BOS to the downside. Last CHoCH was bullish at 185."`
**Bad finding:** `"Structure looks fine"` (no specifics)

### 3. EMA Analysis
**What to analyze:** EMA 9/20/50 alignment and crossovers.
- If visible on chart: Read exact positions relative to price
- If NOT visible: Estimate from price slope and momentum

### 4. RSI Analysis
**What to analyze:** Overbought (>70) / Oversold (<30) / Neutral zone.
- If visible: Read the value directly
- If NOT visible: Estimate from speed/magnitude of recent price moves

### 5. MACD Analysis
**What to analyze:** Histogram direction, signal line crossovers.
- If visible: Read histogram sign and signal cross
- If NOT visible: Estimate from acceleration/deceleration of trend

### 6. Volume Analysis
**What to analyze:** Volume trend relative to price. Is volume confirming? Volume spikes at key levels? Climactic volume?

### 7. Support & Resistance
**What to analyze:** Key horizontal levels, round numbers, prior swing points. Which levels are being tested?

### 8. Candlestick Patterns
**What to analyze:** Significant patterns at key levels.
- Reversal: doji, hammer, engulfing, morning/evening star, shooting star
- Continuation: three white soldiers, rising three methods

### 9. Chart Patterns
**What to analyze:** Active or forming patterns.
- Triangles (ascending, descending, symmetrical)
- Head & shoulders (or inverse)
- Double/triple tops/bottoms
- Flags, pennants, wedges, channels

### 10. Divergences
**What to analyze:** Divergences between price and momentum.
- Bullish divergence: price lower low + RSI/MACD higher low
- Bearish divergence: price higher high + RSI/MACD lower high

### 11. Timeframe Alignment
**What to analyze:** Do all 4 timeframes agree on direction? Which is the "controlling" timeframe? Are shorter timeframes leading or lagging?

---

## data_source Values

| Value | Meaning |
|-------|---------|
| `"chart_visible"` | Indicator/pattern was directly visible and readable on the chart |
| `"price_action_estimate"` | Value was estimated from price structure because indicators weren't visible |
| `"research"` | Finding is derived from web research data (e.g., earnings date) |

---

## JSON Output Schema

The full schema is embedded in the system prompt and maps directly to the `ExpertAnalysis` Pydantic model. Key fields:

```json
{
  "recommendation": "BUY | SELL | WAIT",
  "confidence": 0.0-1.0,
  "confidence_rationale": "string",
  "time_of_trade": "string",
  "trade_timeframe": "INTRADAY | SWING | POSITION",
  "setup_type": "BREAKOUT | PULLBACK | REVERSAL | CONTINUATION",
  "entry_plan": { "trigger": "...", "entry_price": 0.0, "entry_type": "LIMIT | MARKET | STOP" },
  "stop_loss": { "price": 0.0, "rationale": "...", "risk_percent": 0.0 },
  "take_profit": { "target_1": {...}, "target_2": {...}, "risk_reward": "..." },
  "risk_notes": ["..."],
  "evidence_points": ["..."],
  "decision_trace": ["..."],
  "evidence_map": [{ "claim": "...", "sources": [...], "evidence": [...] }],
  "technical_checklist": { /* 11 items */ }
}
```

---

## Class: ExpertTraderAgent

### `__init__(self)`

```python
self.client = AsyncOpenAI(api_key=settings.openai_api_key)
self.model = settings.openai_model  # default: "gpt-4o"
```

---

### `analyze(self, ticker, vision_analyses, research=None, validator_feedback=None) -> ExpertAnalysis`

**Purpose:** Produce a trade recommendation based on vision analyses and research.

**Parameters:**
- `ticker: str` — Stock ticker symbol
- `vision_analyses: list[VisionAnalysis]` — Vision analysis results for each timeframe
- `research: ResearchResult | None` — Optional web research data
- `validator_feedback: str | None` — Optional feedback JSON from the Validator (used in revision cycles)

**Returns:** `ExpertAnalysis` — Complete trade recommendation.

**Step-by-step logic:**

1. **Build analysis context:**
   ```
   --- 1D Timeframe ---
   { full VisionAnalysis JSON for 1D }

   --- 1W Timeframe ---
   { full VisionAnalysis JSON for 1W }
   ...
   ```

2. **Build research context** (if provided):
   ```
   --- Research Data ---
   { full ResearchResult JSON }
   ```

3. **Build feedback context** (if revision cycle):
   ```
   --- IMPORTANT: Senior Trader Feedback (address all points) ---
   { validator feedback JSON }
   ```

4. **Assemble the user prompt:**
   ```
   Analyze {ticker} and produce a trade recommendation.

   Chart Analyses across timeframes:
   {analyses_text}

   {research_text}

   {feedback_text}

   Produce your analysis as JSON matching the required schema.
   ```

5. **Make the API call:**
   - Model: `settings.openai_model` (default `gpt-4o`)
   - `max_tokens=4500` — Generous limit for the detailed JSON output
   - `temperature=0.2` — Low temperature for consistency

6. **Parse the response:**
   - Strip markdown code fences if present
   - Parse JSON
   - Construct `ExpertAnalysis(**data)`

**Error handling:**

| Error | Behavior |
|-------|----------|
| `json.JSONDecodeError` | Returns `ExpertAnalysis` with `confidence=0.1` and error in `confidence_rationale` |
| Any `Exception` | Returns `ExpertAnalysis` with `confidence=0.0` and error in `confidence_rationale` |

---

## Module-Level Singleton

```python
expert_agent = ExpertTraderAgent()
```

---

## Examples

### BUY Scenario
See `models-schemas.md` for a complete BUY example JSON.

### SELL Scenario
```json
{
  "recommendation": "SELL",
  "confidence": 0.72,
  "confidence_rationale": "Bearish divergence confirmed across multiple timeframes with distribution volume",
  "time_of_trade": "Market open or on bounce to $188",
  "trade_timeframe": "SWING",
  "setup_type": "REVERSAL",
  "entry_plan": {
    "trigger": "Break below $185 support with increasing volume",
    "entry_price": 184.50,
    "entry_type": "STOP"
  },
  "stop_loss": {
    "price": 192.00,
    "rationale": "Above recent swing high and EMA 9",
    "risk_percent": 4.1
  },
  "take_profit": {
    "target_1": {"price": 178.00, "rationale": "Prior consolidation zone support"},
    "target_2": {"price": 172.50, "rationale": "200-day moving average area"},
    "risk_reward": "1:1.6"
  },
  "risk_notes": [
    "Counter-trend trade in a longer-term uptrend (1Y still bullish)",
    "Upcoming product launch could trigger reversal"
  ],
  "evidence_points": [
    "1D: Bearish RSI divergence — price made higher high but RSI made lower high",
    "1W: MACD histogram turning negative",
    "1M: Price failed to hold above $190 resistance three times",
    "Research: Insider selling reported last week"
  ],
  "decision_trace": [
    "1. Identified triple top pattern at $190-192 on 1M",
    "2. Confirmed bearish RSI divergence on 1D",
    "3. Volume declining on rallies, expanding on sell-offs",
    "4. 1W MACD crossing bearish below signal line",
    "5. Research confirms insider selling — adds to bearish case",
    "6. Risk: This is counter-trend on 1Y, size position accordingly"
  ]
}
```

### WAIT Scenario
```json
{
  "recommendation": "WAIT",
  "confidence": 0.45,
  "confidence_rationale": "Mixed signals across timeframes with no clear edge",
  "time_of_trade": "Wait for resolution of current consolidation",
  "trade_timeframe": "SWING",
  "setup_type": "CONTINUATION",
  "entry_plan": {
    "trigger": "Wait for breakout above $192 or breakdown below $185",
    "entry_price": 0.0,
    "entry_type": "MARKET"
  },
  "stop_loss": {
    "price": 0.0,
    "rationale": "No position — stop loss not applicable",
    "risk_percent": 0.0
  },
  "take_profit": {
    "target_1": {"price": 0.0, "rationale": "Pending breakout direction"},
    "target_2": {"price": 0.0, "rationale": "Pending breakout direction"},
    "risk_reward": "N/A"
  },
  "risk_notes": [
    "Earnings in 3 days — avoid new positions",
    "Timeframes conflicting: 1D bearish, 1W neutral, 1M bullish"
  ],
  "evidence_points": [
    "1D: Short-term bearish with lower highs forming",
    "1W: Neutral — consolidating in a range",
    "1M: Still bullish but momentum fading",
    "Research: Earnings in 3 days adds binary event risk"
  ],
  "decision_trace": [
    "1. Timeframe conflict: 1D bearish vs 1M bullish",
    "2. No clear resolution — price stuck in 185-192 range",
    "3. Earnings event in 3 days creates unhedgeable gap risk",
    "4. Decision: WAIT for earnings resolution or range breakout"
  ]
}
```
