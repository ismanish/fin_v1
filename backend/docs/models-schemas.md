# Models & Schemas Reference

> **File:** `app/models/schemas.py`
> **Purpose:** Defines all Pydantic models and enums used across the entire pipeline — from vision analysis output to expert recommendations and validator reviews.
> **Dependencies:** `pydantic.BaseModel`, `pydantic.Field`, `enum.Enum`, `datetime`, `typing.Any`

---

## Enums

### TrendDirection
Describes the dominant price trend direction.

| Value | When Used |
|-------|-----------|
| `BULLISH` | Price making higher highs and higher lows |
| `BEARISH` | Price making lower highs and lower lows |
| `SIDEWAYS` | No clear directional bias; range-bound |

### TrendStrength
Intensity of the identified trend.

| Value | When Used |
|-------|-----------|
| `STRONG` | Clear, well-defined trend with momentum confirmation |
| `MODERATE` | Trend present but with some consolidation or mixed signals |
| `WEAK` | Barely discernible trend; frequent reversals |

### EMAAlignment
Relative positioning of EMA 9, 20, and 50 lines.

| Value | When Used |
|-------|-----------|
| `BULLISH` | EMA 9 > EMA 20 > EMA 50 (stacked bullish) |
| `BEARISH` | EMA 9 < EMA 20 < EMA 50 (stacked bearish) |
| `MIXED` | No clear stacking order |

### RSICondition

| Value | When Used |
|-------|-----------|
| `NEUTRAL` | RSI between 30 and 70 |
| `OVERBOUGHT` | RSI above 70 |
| `OVERSOLD` | RSI below 30 |

### Divergence

| Value | When Used |
|-------|-----------|
| `NONE` | No divergence detected |
| `BULLISH` | Price makes lower low but indicator makes higher low |
| `BEARISH` | Price makes higher high but indicator makes lower high |

### MACDHistogram

| Value | When Used |
|-------|-----------|
| `POSITIVE` | MACD histogram bars above zero |
| `NEGATIVE` | MACD histogram bars below zero |

### SignalCross

| Value | When Used |
|-------|-----------|
| `BULLISH` | MACD line crossing above signal line |
| `BEARISH` | MACD line crossing below signal line |
| `NONE` | No recent crossover |

### VolumeLevel

| Value | When Used |
|-------|-----------|
| `ABOVE_AVERAGE` | Current volume exceeds the 20-period moving average |
| `BELOW_AVERAGE` | Current volume is below the 20-period average |
| `AVERAGE` | Volume approximately at the average level |

### Recommendation

| Value | When Used |
|-------|-----------|
| `BUY` | Expert recommends entering a long position |
| `SELL` | Expert recommends entering a short position or exiting longs |
| `WAIT` | No clear setup; stay on the sidelines |

### TradeTimeframe

| Value | When Used |
|-------|-----------|
| `INTRADAY` | Trade expected to close within the same session |
| `SWING` | Trade expected to last days to weeks |
| `POSITION` | Trade expected to last weeks to months |

### SetupType

| Value | When Used |
|-------|-----------|
| `BREAKOUT` | Price breaking through a key level |
| `PULLBACK` | Price retracing in a trend for a better entry |
| `REVERSAL` | Price changing direction at a key level |
| `CONTINUATION` | Price resuming in the direction of the existing trend |

### EntryType

| Value | When Used |
|-------|-----------|
| `LIMIT` | Enter at a specific price or better |
| `MARKET` | Enter at the current market price |
| `STOP` | Enter when price reaches a trigger level |

### ValidationStatus

| Value | When Used |
|-------|-----------|
| `APPROVE` | Validator accepts the expert's analysis |
| `REVISE` | Validator requests changes from the expert |

### JobStatus

| Value | When Used |
|-------|-----------|
| `queued` | Job created but pipeline not yet started |
| `running` | Pipeline is actively executing |
| `completed` | Pipeline finished successfully |
| `failed` | Pipeline encountered an error |

---

## Vision Analysis Models

### Trend
```python
class Trend(BaseModel):
    direction: TrendDirection = TrendDirection.SIDEWAYS
    structure: str = ""           # e.g., "Higher highs/higher lows"
    strength: TrendStrength = TrendStrength.MODERATE
```

### KeyLevels
```python
class KeyLevels(BaseModel):
    support: list[float] = Field(default_factory=list)       # Support price levels
    resistance: list[float] = Field(default_factory=list)    # Resistance price levels
```

### RSIIndicator
```python
class RSIIndicator(BaseModel):
    value: float = 50                             # RSI reading (0-100)
    condition: RSICondition = RSICondition.NEUTRAL
    divergence: Divergence = Divergence.NONE
```

### MACDIndicator
```python
class MACDIndicator(BaseModel):
    histogram: MACDHistogram = MACDHistogram.POSITIVE
    signal_cross: SignalCross = SignalCross.NONE
    divergence: Divergence = Divergence.NONE
```

### Indicators
```python
class Indicators(BaseModel):
    ema_alignment: EMAAlignment = EMAAlignment.MIXED
    ema_9: str = ""        # "above price" or "below price"
    ema_20: str = ""
    ema_50: str = ""
    rsi: RSIIndicator = Field(default_factory=RSIIndicator)
    macd: MACDIndicator = Field(default_factory=MACDIndicator)
    volume: VolumeLevel = VolumeLevel.AVERAGE
```

### VisionAnalysis
The output of GPT-4o vision analysis for a single timeframe chart.

```python
class VisionAnalysis(BaseModel):
    timeframe: str                                      # "1D", "1W", "1M", "1Y"
    timestamp: str = ""                                 # ISO timestamp
    trend: Trend = Field(default_factory=Trend)
    key_levels: KeyLevels = Field(default_factory=KeyLevels)
    indicators: Indicators = Field(default_factory=Indicators)
    patterns: list[str] = Field(default_factory=list)   # e.g., ["bull flag", "double bottom"]
    observations: list[str] = Field(default_factory=list)
    confidence: float = 0.5                             # 0.0 to 1.0
    indicators_visible: bool | None = Field(
        default=None,
        description="Whether technical indicators were visible on the chart"
    )
```

**Example — Complete 1D Vision Analysis:**
```json
{
  "timeframe": "1D",
  "timestamp": "2025-01-15T14:30:00+00:00",
  "indicators_visible": true,
  "trend": {
    "direction": "BULLISH",
    "structure": "Higher highs and higher lows with clean impulse moves",
    "strength": "STRONG"
  },
  "key_levels": {
    "support": [185.50, 182.00, 178.25],
    "resistance": [192.00, 195.50, 200.00]
  },
  "indicators": {
    "ema_alignment": "BULLISH",
    "ema_9": "above price",
    "ema_20": "above price",
    "ema_50": "below price",
    "rsi": {
      "value": 62.5,
      "condition": "NEUTRAL",
      "divergence": "NONE"
    },
    "macd": {
      "histogram": "POSITIVE",
      "signal_cross": "BULLISH",
      "divergence": "NONE"
    },
    "volume": "ABOVE_AVERAGE"
  },
  "patterns": ["bull flag", "breakout attempt above consolidation"],
  "observations": [
    "Price testing resistance at 192.00 with increasing volume",
    "EMA 9 acting as dynamic support during pullbacks",
    "Volume spike on most recent bullish candle confirms momentum"
  ],
  "confidence": 0.78
}
```

---

## Expert Trader Agent Models

### EntryPlan
```python
class EntryPlan(BaseModel):
    trigger: str = ""               # "Break and close above $192 with volume"
    entry_price: float = 0.0        # Specific price level
    entry_type: EntryType = EntryType.MARKET
```

### StopLoss
```python
class StopLoss(BaseModel):
    price: float = 0.0              # Stop loss price level
    rationale: str = ""             # "Below EMA 50 and recent swing low"
    risk_percent: float = 0.0       # Percentage risk from entry
```

### TakeProfit
```python
class TakeProfit(BaseModel):
    target_1: dict[str, Any] = Field(default_factory=dict)  # {"price": 198.0, "rationale": "..."}
    target_2: dict[str, Any] = Field(default_factory=dict)  # {"price": 205.0, "rationale": "..."}
    risk_reward: str = ""           # "1:2.6"
```

### EvidenceSource
```python
class EvidenceSource(BaseModel):
    source: str = ""                # "1M_chart", "1D_chart", "research"
    observation: str = ""           # "Higher highs pattern on monthly"
```

### EvidenceMapEntry
```python
class EvidenceMapEntry(BaseModel):
    claim: str = ""                               # "Uptrend intact on higher timeframes"
    sources: list[str] = Field(default_factory=list)  # ["1M_trend_structure", "1Y_trend_structure"]
    evidence: list[EvidenceSource] = Field(default_factory=list)
```

### ChecklistItem
```python
class ChecklistItem(BaseModel):
    item: str = ""              # "Trend Structure"
    finding: str = ""           # Substantive analysis text
    data_source: str = ""       # "chart_visible" | "price_action_estimate" | "research"
```

### TechnicalChecklist
The mandatory 11-item checklist that the Expert must complete:

```python
class TechnicalChecklist(BaseModel):
    trend_structure: ChecklistItem        # 1. Higher highs/lows analysis
    market_structure: ChecklistItem       # 2. BOS/CHoCH analysis
    ema_analysis: ChecklistItem           # 3. EMA 9/20/50 alignment
    rsi_analysis: ChecklistItem           # 4. RSI overbought/oversold
    macd_analysis: ChecklistItem          # 5. MACD histogram & crossovers
    volume_analysis: ChecklistItem        # 6. Volume confirmation
    support_resistance: ChecklistItem     # 7. Key horizontal levels
    candlestick_patterns: ChecklistItem   # 8. Reversal/continuation patterns
    chart_patterns: ChecklistItem         # 9. Triangles, H&S, etc.
    divergences: ChecklistItem            # 10. Price vs momentum divergences
    timeframe_alignment: ChecklistItem    # 11. Multi-timeframe agreement
```

### ExpertAnalysis
The full output of the Expert Trader Agent.

```python
class ExpertAnalysis(BaseModel):
    recommendation: Recommendation = Recommendation.WAIT
    confidence: float = 0.5
    confidence_rationale: str = ""
    time_of_trade: str = ""
    trade_timeframe: TradeTimeframe = TradeTimeframe.SWING
    setup_type: SetupType = SetupType.CONTINUATION
    entry_plan: EntryPlan
    stop_loss: StopLoss
    take_profit: TakeProfit
    risk_notes: list[str]
    evidence_points: list[str]
    decision_trace: list[str]
    evidence_map: list[EvidenceMapEntry]
    technical_checklist: TechnicalChecklist
```

**Example — BUY Recommendation:**
```json
{
  "recommendation": "BUY",
  "confidence": 0.78,
  "confidence_rationale": "Strong alignment across 3/4 timeframes with volume confirmation",
  "time_of_trade": "Next session open or on pullback to $188",
  "trade_timeframe": "SWING",
  "setup_type": "BREAKOUT",
  "entry_plan": {
    "trigger": "Break and close above $192 on daily with above-average volume",
    "entry_price": 192.50,
    "entry_type": "LIMIT"
  },
  "stop_loss": {
    "price": 185.00,
    "rationale": "Below EMA 50 and the most recent swing low at 185.30",
    "risk_percent": 3.9
  },
  "take_profit": {
    "target_1": {"price": 200.00, "rationale": "Psychological round number and prior resistance"},
    "target_2": {"price": 208.50, "rationale": "Measured move from the consolidation pattern"},
    "risk_reward": "1:2.1"
  },
  "risk_notes": [
    "Earnings report in 12 days could cause gap risk",
    "Broader market (SPY) showing signs of distribution on weekly"
  ],
  "evidence_points": [
    "1D: Bull flag breakout with increasing volume",
    "1W: MACD crossed bullish above zero line",
    "1M: Price above all major EMAs with bullish alignment",
    "Research: Analyst consensus is 'Overweight' with $210 average target"
  ],
  "decision_trace": [
    "1. Observed bullish structure on 1M and 1Y (higher highs/lows intact)",
    "2. Confirmed RSI neutral (62) — not yet overbought",
    "3. 1W MACD bullish cross provides momentum confirmation",
    "4. 1D bull flag pattern with volume confirmation",
    "5. Research supports with positive analyst sentiment",
    "6. Risk: Earnings in 12 days warrants tighter position sizing"
  ],
  "evidence_map": [
    {
      "claim": "Uptrend intact on higher timeframes",
      "sources": ["1M_chart", "1Y_chart"],
      "evidence": [
        {"source": "1M_chart", "observation": "Consistent higher highs and higher lows since Q2"},
        {"source": "1Y_chart", "observation": "Price above EMA 50 for 8 consecutive months"}
      ]
    },
    {
      "claim": "Breakout setup forming on daily",
      "sources": ["1D_chart", "1D_volume"],
      "evidence": [
        {"source": "1D_chart", "observation": "Bull flag consolidation pattern near highs"},
        {"source": "1D_volume", "observation": "Volume expanding on up-days, contracting on pullbacks"}
      ]
    }
  ],
  "technical_checklist": {
    "trend_structure": {
      "item": "Trend Structure",
      "finding": "Confirmed uptrend: 1D shows higher highs (189→192), 1W shows higher lows (180→185)",
      "data_source": "chart_visible"
    },
    "market_structure": {
      "item": "Market Structure",
      "finding": "Structure intact. No break of structure (BOS) to the downside. Last CHoCH was bullish at 185.",
      "data_source": "chart_visible"
    },
    "ema_analysis": {
      "item": "EMA Analysis",
      "finding": "EMA 9 (190.50) > EMA 20 (188.20) > EMA 50 (184.80). Bullish stack confirmed.",
      "data_source": "chart_visible"
    },
    "rsi_analysis": {
      "item": "RSI Analysis",
      "finding": "RSI at 62.5, neutral zone with room to run before overbought. No divergence.",
      "data_source": "chart_visible"
    },
    "macd_analysis": {
      "item": "MACD Analysis",
      "finding": "MACD histogram positive and expanding. Recent bullish signal cross on 1W.",
      "data_source": "chart_visible"
    },
    "volume_analysis": {
      "item": "Volume Analysis",
      "finding": "Volume above 20-day average on last 3 up-days. Confirming bullish momentum.",
      "data_source": "chart_visible"
    },
    "support_resistance": {
      "item": "Support & Resistance",
      "finding": "Support: 185.50 (EMA 50 + swing low), 182.00 (prior breakout). Resistance: 192.00 (current), 200.00 (round number).",
      "data_source": "chart_visible"
    },
    "candlestick_patterns": {
      "item": "Candlestick Patterns",
      "finding": "Bullish engulfing on 1D two sessions ago at 188 support. No bearish reversal patterns visible.",
      "data_source": "chart_visible"
    },
    "chart_patterns": {
      "item": "Chart Patterns",
      "finding": "Bull flag forming on 1D between 189-192 after impulse move from 182. Measured target ~200.",
      "data_source": "chart_visible"
    },
    "divergences": {
      "item": "Divergences",
      "finding": "No divergences on 1D. RSI and MACD confirming price action. 1W also clean.",
      "data_source": "chart_visible"
    },
    "timeframe_alignment": {
      "item": "Timeframe Alignment",
      "finding": "3/4 timeframes bullish (1D, 1W, 1M). 1Y neutral/sideways. 1W is controlling timeframe.",
      "data_source": "chart_visible"
    }
  }
}
```

---

## Validator Agent Models

### ValidationCheck
```python
class ValidationCheck(BaseModel):
    passed: bool = True       # Using 'passed' to avoid Python's 'pass' keyword
    notes: str = ""           # Explanation of the check result
```

### ValidationChecks
The 7-point review criteria:

```python
class ValidationChecks(BaseModel):
    logical_consistency: ValidationCheck     # Does evidence support conclusions?
    risk_assessment: ValidationCheck         # Is stop loss appropriate?
    timeframe_alignment: ValidationCheck     # Do timeframes agree?
    missed_signals: ValidationCheck          # Any important patterns missed?
    bias_detection: ValidationCheck          # Cherry-picking or confirmation bias?
    market_context: ValidationCheck          # Broader market considered?
    checklist_coverage: ValidationCheck      # All 11 checklist items completed?
```

### ConfidenceAdjustment
```python
class ConfidenceAdjustment(BaseModel):
    original: float = 0.0     # Expert's original confidence
    adjusted: float = 0.0     # Validator's adjusted confidence
    reason: str = ""          # Why the adjustment was made
```

### ValidatorReview
```python
class ValidatorReview(BaseModel):
    status: ValidationStatus = ValidationStatus.APPROVE
    validation_checks: ValidationChecks
    issues_found: list[str]             # List of identified issues
    requested_changes: list[str]        # Changes the expert must address
    risk_flags: list[str]               # Additional risk warnings
    confidence_adjustment: ConfidenceAdjustment
    final_amendments: list[str]         # Post-approval notes
```

**Example — APPROVE Response:**
```json
{
  "status": "APPROVE",
  "validation_checks": {
    "logical_consistency": {"passed": true, "notes": "Evidence strongly supports BUY conclusion across multiple timeframes"},
    "risk_assessment": {"passed": true, "notes": "Stop loss at 185.00 is well-placed below EMA 50 and swing low. Risk/reward of 1:2.1 is acceptable."},
    "timeframe_alignment": {"passed": true, "notes": "3/4 timeframes bullish. 1Y neutral is acknowledged in risk notes."},
    "missed_signals": {"passed": true, "notes": "All major signals identified. Volume analysis is thorough."},
    "bias_detection": {"passed": true, "notes": "Balanced analysis with appropriate risk notes about earnings and market weakness."},
    "market_context": {"passed": true, "notes": "SPY distribution risk mentioned. Broader market context considered."},
    "checklist_coverage": {"passed": true, "notes": "All 11 items completed with substantive findings and proper data source attribution."}
  },
  "issues_found": [],
  "requested_changes": [],
  "risk_flags": ["Earnings in 12 days — consider reducing position size by 50%"],
  "confidence_adjustment": {
    "original": 0.78,
    "adjusted": 0.75,
    "reason": "Slight reduction due to upcoming earnings risk within swing trade timeframe"
  },
  "final_amendments": [
    "Consider scaling into position: 50% now, 50% after earnings if setup still valid"
  ]
}
```

**Example — REVISE Response:**
```json
{
  "status": "REVISE",
  "validation_checks": {
    "logical_consistency": {"passed": true, "notes": "Core thesis is sound"},
    "risk_assessment": {"passed": true, "notes": "Stop loss placement is reasonable"},
    "timeframe_alignment": {"passed": false, "notes": "1D showing bearish RSI divergence not addressed in analysis"},
    "missed_signals": {"passed": false, "notes": "MACD bearish divergence forming on 1D timeframe was not mentioned"},
    "bias_detection": {"passed": true, "notes": "No cherry-picking detected"},
    "market_context": {"passed": false, "notes": "SPY trend analysis not included — broader market in correction"},
    "checklist_coverage": {"passed": false, "notes": "Divergences checklist item says 'none' but 1D RSI shows bearish divergence"}
  },
  "issues_found": [
    "1D RSI bearish divergence was not identified in the divergences checklist item",
    "Broader market (SPY) is in a short-term correction — not addressed",
    "Checklist divergences item contradicts visible chart data"
  ],
  "requested_changes": [
    "Update divergences checklist item with the 1D RSI bearish divergence finding",
    "Add SPY trend context to risk notes and market context",
    "Reassess confidence level given the unaddressed divergence"
  ],
  "risk_flags": [
    "Bearish RSI divergence on 1D could lead to a short-term pullback",
    "SPY below its 20-day EMA — risk-off environment"
  ],
  "confidence_adjustment": {
    "original": 0.78,
    "adjusted": 0.65,
    "reason": "Unaddressed bearish divergence and adverse market context reduce reliability"
  },
  "final_amendments": []
}
```

---

## Research Models

### Headline
```python
class Headline(BaseModel):
    title: str = ""         # "Apple Reports Record Q4 Revenue"
    date: str = ""          # "2025-01-15" or ISO timestamp
    source: str = ""        # "reuters.com"
```

### EventRisk
```python
class EventRisk(BaseModel):
    next_earnings: str = ""                     # "2025-01-30"
    upcoming_events: list[str] = Field(default_factory=list)
```

### ResearchResult
```python
class ResearchResult(BaseModel):
    ticker: str = ""
    search_timestamp: str = ""
    headlines: list[Headline]
    themes: list[str]                   # ["earnings beat", "AI expansion"]
    event_risk: EventRisk
    sentiment_summary: str = ""
    sources: list[str]
    disclaimer: str = "Research summary may be incomplete. Verify with primary sources."
```

**Example:**
```json
{
  "ticker": "AAPL",
  "search_timestamp": "2025-01-15T14:30:00+00:00",
  "headlines": [
    {"title": "Apple Reports Record Holiday Quarter Revenue", "date": "2025-01-14", "source": "reuters.com"},
    {"title": "AAPL: Analysts Raise Price Targets After Earnings Beat", "date": "2025-01-14", "source": "cnbc.com"},
    {"title": "Apple's AI Strategy Driving Services Growth", "date": "2025-01-13", "source": "bloomberg.com"}
  ],
  "themes": ["earnings beat", "analyst upgrade", "AI expansion", "services growth"],
  "event_risk": {
    "next_earnings": "2025-04-24",
    "upcoming_events": ["WWDC 2025 in June", "iPhone 17 launch expected September"]
  },
  "sentiment_summary": "Market sentiment toward AAPL is strongly positive following a record Q4 earnings beat. Analysts are raising price targets with consensus moving to $230. The AI integration strategy and services revenue growth are key bullish catalysts.",
  "sources": ["reuters.com", "cnbc.com", "bloomberg.com", "seekingalpha.com"],
  "disclaimer": "Research summary may be incomplete. Verify with primary sources."
}
```

---

## Job Models

### ProgressInfo
```python
class ProgressInfo(BaseModel):
    current_step: str = ""                          # "vision_analysis"
    steps_completed: list[str] = Field(default_factory=list)
    steps_remaining: list[str] = Field(default_factory=list)
    percent: int = 0                                # 0-100
```

### JobStatusResponse
```python
class JobStatusResponse(BaseModel):
    job_id: str
    status: JobStatus = JobStatus.QUEUED
    ticker: str = ""
    progress: ProgressInfo
    logs: list[str]
    created_at: str = ""
    updated_at: str = ""
```

### ScoutResult
The final output of the complete pipeline.

```python
class ScoutResult(BaseModel):
    job_id: str
    ticker: str
    status: JobStatus = JobStatus.COMPLETED
    screenshots: dict[str, str]                  # timeframe -> URL
    vision_analyses: list[VisionAnalysis]
    research: ResearchResult | None = None
    expert_analysis: ExpertAnalysis
    validator_review: ValidatorReview
    revision_history: list[dict[str, Any]]
    final_recommendation: Recommendation = Recommendation.WAIT
    final_confidence: float = 0.5
    chart_source: str = ""                       # "tradingview" or "api_generated"
    created_at: str = ""
    completed_at: str = ""
    disclaimer: str = "This analysis is for EDUCATIONAL..."
```

---

## Pydantic Features Used

| Feature | Usage |
|---------|-------|
| `Field(default_factory=list)` | Mutable default values for list/dict fields |
| `Field(default_factory=SubModel)` | Nested model defaults (e.g., `Trend`, `KeyLevels`) |
| `Field(description=...)` | Field-level documentation (e.g., `indicators_visible`) |
| `model_dump()` | Serialize model to dict (used for JSON storage and API responses) |
| `str, Enum` | All enums inherit from both `str` and `Enum` for JSON serialization |
| `BaseModel(**data)` | Constructor-based deserialization from dict/JSON |
