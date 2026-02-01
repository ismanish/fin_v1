# Validator Agent

> **File:** `app/services/agents/validator.py`
> **Purpose:** Senior Trader Validation Agent that reviews and validates the Expert Trader's analysis against 7 review criteria, checking for logical consistency, risk assessment quality, and completeness of the 11-item technical checklist.
> **Dependencies:** `openai.AsyncOpenAI`, `json`, `app.config.settings`, `app.models.schemas.ValidatorReview`, `app.models.schemas.ExpertAnalysis`, `app.models.schemas.VisionAnalysis`

---

## System Prompt (VALIDATOR_SYSTEM_PROMPT)

**Persona:** Senior Trader and Risk Manager with 30+ years of experience who has survived multiple market cycles, crashes, and black swan events.

**Task:** Validate the Expert Trader's analysis and recommendation.

---

## 7-Point Review Criteria

### 1. Logical Consistency
**Question:** Does the evidence support the conclusions?
- Are the evidence_points actually consistent with the recommendation?
- Does the decision_trace flow logically?
- Are there contradictions between different sections?

### 2. Risk Assessment
**Question:** Is the stop loss appropriate? Is position sizing mentioned?
- Is the stop loss at a technically meaningful level?
- Is the risk/reward ratio reasonable (preferably > 1:1.5)?
- Does `risk_percent` match the distance between entry and stop?

### 3. Timeframe Alignment
**Question:** Do timeframes agree or conflict?
- Are conflicting timeframes acknowledged?
- Is the "controlling" timeframe identified?
- Does the recommendation align with the higher timeframes?

### 4. Missing Signals
**Question:** Did the Expert miss important patterns or risks?
- Compare Expert's analysis against the original vision data
- Check for patterns or signals visible in the vision data but not mentioned
- Look for divergences that should have been flagged

### 5. Bias Detection
**Question:** Is there cherry-picking or confirmation bias?
- Does the Expert only cite evidence supporting their recommendation?
- Are contrary signals dismissed without justification?
- Is the confidence level inflated relative to the evidence strength?

### 6. Market Context
**Question:** Is broader market context considered?
- Is SPY/QQQ trend mentioned?
- Are sector-level trends considered?
- Are macro events (FOMC, earnings season) factored in?

### 7. Checklist Coverage
**Question:** Did the Expert complete ALL 11 mandatory checklist items?
- Every item must have a substantive finding (not empty or generic)
- Items sourced from `"price_action_estimate"` should have clear reasoning
- Flag any items the Expert skipped or filled with boilerplate

---

## JSON Output Schema

```json
{
  "status": "APPROVE | REVISE",
  "validation_checks": {
    "logical_consistency": {"passed": true/false, "notes": "string"},
    "risk_assessment": {"passed": true/false, "notes": "string"},
    "timeframe_alignment": {"passed": true/false, "notes": "string"},
    "missed_signals": {"passed": true/false, "notes": "string"},
    "bias_detection": {"passed": true/false, "notes": "string"},
    "market_context": {"passed": true/false, "notes": "string"},
    "checklist_coverage": {"passed": true/false, "notes": "string"}
  },
  "issues_found": ["string"],
  "requested_changes": ["string"],
  "risk_flags": ["string"],
  "confidence_adjustment": {
    "original": 0.0,
    "adjusted": 0.0,
    "reason": "string"
  },
  "final_amendments": ["string"]
}
```

---

## Class: ValidatorAgent

### `__init__(self)`

```python
self.client = AsyncOpenAI(api_key=settings.openai_api_key)
self.model = settings.openai_model  # default: "gpt-4o"
```

---

### `validate(self, ticker, expert_analysis, vision_analyses, attempt=1) -> ValidatorReview`

**Purpose:** Review the expert's analysis for consistency and risk.

**Parameters:**
- `ticker: str` — Stock ticker symbol
- `expert_analysis: ExpertAnalysis` — The expert's complete analysis to review
- `vision_analyses: list[VisionAnalysis]` — Original chart data for cross-referencing
- `attempt: int` — Review attempt number (increments in revision loop)

**Returns:** `ValidatorReview` — Validation result with status APPROVE or REVISE.

**Step-by-step logic:**

1. **Serialize expert analysis** to JSON string (indented, readable)

2. **Build vision context** — Serialize each timeframe's vision analysis:
   ```
   --- 1D ---
   { full VisionAnalysis JSON }
   --- 1W ---
   { full VisionAnalysis JSON }
   ...
   ```

3. **Assemble user prompt:**
   ```
   Review this Expert Trader analysis for {ticker} (review attempt {attempt}).

   Expert Analysis:
   {expert_text}

   Original Chart Data:
   {vision_text}

   Validate the analysis against the review criteria and produce your assessment.

   Pay special attention to whether the Expert completed all 11 mandatory
   technical checklist items with substantive findings. REVISE if any items
   are missing or lack proper analysis.
   ```

4. **Make the API call:**
   - Model: `settings.openai_model`
   - `max_tokens=2500`
   - `temperature=0.2`

5. **Parse the response:**
   - Strip markdown code fences
   - Parse JSON

6. **Map "pass" to "passed":**
   The GPT model might output `"pass": true` instead of `"passed": true` (since "pass" is the natural English word). The code handles this:
   ```python
   if "validation_checks" in data:
       for check_name, check_val in data["validation_checks"].items():
           if isinstance(check_val, dict) and "pass" in check_val:
               check_val["passed"] = check_val.pop("pass")
   ```

7. Construct and return `ValidatorReview(**data)`

**Error handling:**

| Error | Behavior |
|-------|----------|
| `json.JSONDecodeError` | Returns APPROVE with "parsing failed" in `issues_found` and caution amendment |
| Any `Exception` | Returns APPROVE with error in `issues_found` and caution amendment |

On error, the validator defaults to APPROVE (not REVISE) to avoid blocking the pipeline, but adds warning amendments.

---

## Module-Level Singleton

```python
validator_agent = ValidatorAgent()
```

---

## Example: APPROVE Response

```json
{
  "status": "APPROVE",
  "validation_checks": {
    "logical_consistency": {
      "passed": true,
      "notes": "Evidence strongly supports the BUY conclusion. Decision trace follows a clear logical flow from multi-timeframe analysis to entry plan."
    },
    "risk_assessment": {
      "passed": true,
      "notes": "Stop loss at 185.00 is well-placed below EMA 50 and swing low. Risk of 3.9% is within acceptable bounds. R:R of 1:2.1 is favorable."
    },
    "timeframe_alignment": {
      "passed": true,
      "notes": "3/4 timeframes bullish. 1Y neutral is properly acknowledged. Controlling timeframe (1W) correctly identified."
    },
    "missed_signals": {
      "passed": true,
      "notes": "All major signals from the vision data are accounted for in the analysis."
    },
    "bias_detection": {
      "passed": true,
      "notes": "Analysis includes risk notes about earnings and market weakness. Not cherry-picking."
    },
    "market_context": {
      "passed": true,
      "notes": "SPY distribution risk mentioned in risk notes."
    },
    "checklist_coverage": {
      "passed": true,
      "notes": "All 11 items completed with substantive findings. Data sources properly attributed."
    }
  },
  "issues_found": [],
  "requested_changes": [],
  "risk_flags": [
    "Earnings in 12 days — consider reducing position size by 50%"
  ],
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

---

## Example: REVISE Response with Detailed Notes

```json
{
  "status": "REVISE",
  "validation_checks": {
    "logical_consistency": {
      "passed": true,
      "notes": "Core thesis is sound, but one inconsistency noted in the divergences section"
    },
    "risk_assessment": {
      "passed": true,
      "notes": "Stop loss and risk/reward are appropriate"
    },
    "timeframe_alignment": {
      "passed": false,
      "notes": "1D showing bearish RSI divergence that conflicts with the bullish recommendation. This conflict is not acknowledged."
    },
    "missed_signals": {
      "passed": false,
      "notes": "MACD bearish divergence forming on 1D was not identified. Vision data clearly shows RSI at 72 on 1D but Expert reports 62."
    },
    "bias_detection": {
      "passed": true,
      "notes": "No cherry-picking detected outside of the missed signals"
    },
    "market_context": {
      "passed": false,
      "notes": "SPY is in a 5-day downtrend with the 20-day EMA broken. This is a significant headwind not addressed."
    },
    "checklist_coverage": {
      "passed": false,
      "notes": "Divergences item says 'NONE' but 1D RSI shows bearish divergence in the vision data. This is a factual error."
    }
  },
  "issues_found": [
    "1D RSI divergence (bearish) visible in vision data but listed as NONE in checklist",
    "RSI value mismatch: Vision shows 72, Expert reports 62",
    "Broader market (SPY) in short-term correction — not addressed in risk notes or market context"
  ],
  "requested_changes": [
    "Correct the RSI reading to match the vision data (72, not 62)",
    "Update divergences checklist item to reflect the bearish RSI divergence on 1D",
    "Add SPY trend context to risk notes",
    "Reassess confidence given the unaddressed divergence and market headwind"
  ],
  "risk_flags": [
    "Bearish RSI divergence on 1D often precedes short-term pullbacks",
    "SPY below 20-day EMA — risk-off market environment",
    "Earnings in 12 days adds gap risk"
  ],
  "confidence_adjustment": {
    "original": 0.78,
    "adjusted": 0.58,
    "reason": "Significant data errors and unaddressed divergence plus adverse market context"
  },
  "final_amendments": []
}
```
