# Agent Orchestrator

> **File:** `app/services/agents/orchestrator.py`
> **Purpose:** Manages the Expert → Validator feedback loop, running up to `max_cycles + 1` iterations until the Validator approves or the maximum is reached.
> **Dependencies:** `app.services.agents.expert.expert_agent`, `app.services.agents.validator.validator_agent`, `app.storage.artifacts.artifact_store`, `app.config.settings`, `app.models.schemas`

---

## Class: AgentOrchestrator

### `__init__(self)`

```python
self.max_cycles = settings.max_revision_cycles  # default: 2
```

This means the pipeline runs **up to 3 total cycles** (1 initial + 2 revisions).

---

### `run_analysis_pipeline(self, job_id, ticker, vision_analyses, research=None) -> tuple[ExpertAnalysis, ValidatorReview, list[dict]]`

**Purpose:** Run the full agent pipeline with a revision loop.

**Parameters:**
- `job_id: str` — Job identifier for artifact storage and logging
- `ticker: str` — Stock ticker symbol
- `vision_analyses: list[VisionAnalysis]` — Vision analysis results from all timeframes
- `research: ResearchResult | None` — Optional research data

**Returns:** Tuple of:
- `ExpertAnalysis` — Final expert analysis (after all revisions)
- `ValidatorReview` — Final validator review
- `list[dict]` — Revision history (one entry per cycle)

---

### Full Loop Walkthrough

```
Cycle 1 (initial analysis):
    Expert → analyze(ticker, vision, research, feedback=None)
    Validator → validate(ticker, expert_output, vision, attempt=1)

    If APPROVE → return immediately
    If REVISE → prepare feedback for cycle 2

Cycle 2 (first revision):
    Expert → analyze(ticker, vision, research, feedback=validator_feedback_json)
    Validator → validate(ticker, expert_output, vision, attempt=2)

    If APPROVE → return
    If REVISE → prepare feedback for cycle 3

Cycle 3 (max_cycles reached):
    Expert → analyze(ticker, vision, research, feedback=validator_feedback_json)
    Validator → validate(ticker, expert_output, vision, attempt=3)

    If APPROVE → return
    If REVISE → append WARNING to final_amendments, return anyway
```

**Step-by-step for each cycle:**

1. Log cycle start: `"INFO | Expert analysis started (cycle {N})"`
2. Call `expert_agent.analyze()` with:
   - `ticker`
   - `vision_analyses`
   - `research`
   - `validator_feedback` (None for first cycle, JSON string for subsequent)
3. Save expert output as `expert_analysis_v{N}.json`
4. Log: `"INFO | Expert analysis complete (cycle {N})"`
5. Log: `"INFO | Validator review started (cycle {N})"`
6. Call `validator_agent.validate()` with:
   - `ticker`
   - `expert_analysis` from this cycle
   - `vision_analyses`
   - `attempt=cycle_num`
7. Save validator output as `validator_review_v{N}.json`
8. Record cycle in `revision_history`
9. Check validator status:
   - **APPROVE** → Log approval, return results
   - **REVISE** (not last cycle) → Build feedback JSON, continue loop
   - **REVISE** (last cycle) → Log warning, append "WARNING: Maximum revision cycles reached" to `final_amendments`, return

---

### Validator Feedback Format

When the Validator returns REVISE, the feedback passed to the Expert in the next cycle is a JSON string:

```json
{
  "issues": [
    "1D RSI divergence was not identified",
    "Broader market direction not considered"
  ],
  "changes_requested": [
    "Address the RSI divergence on 1D timeframe",
    "Include SPY trend context in risk notes"
  ],
  "risk_flags": [
    "Earnings event within trade timeframe"
  ]
}
```

This gets prepended with:
```
--- IMPORTANT: Senior Trader Feedback (address all points) ---
```

---

### Revision History Structure

Each cycle produces an entry:

```python
{
    "cycle": 1,
    "expert_recommendation": "BUY",      # Recommendation.value
    "expert_confidence": 0.78,
    "validator_status": "REVISE",         # ValidationStatus.value
    "issues_found": ["..."],
    "requested_changes": ["..."],
}
```

---

### Max Cycles Behavior

When `max_cycles=2` (default):
- Cycle 1: Initial analysis
- Cycle 2: First revision (if needed)
- Cycle 3: Second revision (if needed) — **final cycle**

If the Validator still returns REVISE after the final cycle:
1. Log: `"WARN | Max revision cycles reached - proceeding with disclaimer"`
2. Append to `validator_review.final_amendments`: `"WARNING: Maximum revision cycles reached. Validation incomplete."`
3. Return the last expert analysis and validator review as-is

---

## Module-Level Singleton

```python
orchestrator = AgentOrchestrator()
```

---

## Example: 3-Cycle Revision History

```json
[
  {
    "cycle": 1,
    "expert_recommendation": "BUY",
    "expert_confidence": 0.82,
    "validator_status": "REVISE",
    "issues_found": [
      "RSI divergence on 1D not addressed",
      "No broader market context"
    ],
    "requested_changes": [
      "Address 1D RSI bearish divergence",
      "Add SPY trend analysis to risk notes"
    ]
  },
  {
    "cycle": 2,
    "expert_recommendation": "BUY",
    "expert_confidence": 0.73,
    "validator_status": "REVISE",
    "issues_found": [
      "RSI divergence now mentioned but confidence not adjusted enough",
      "SPY context added but risk notes don't reflect position sizing adjustment"
    ],
    "requested_changes": [
      "Further reduce confidence given cumulative risks",
      "Add explicit position sizing recommendation"
    ]
  },
  {
    "cycle": 3,
    "expert_recommendation": "BUY",
    "expert_confidence": 0.68,
    "validator_status": "APPROVE",
    "issues_found": [],
    "requested_changes": []
  }
]
```

This shows progressive improvement:
- **Cycle 1:** Confidence 0.82 → REVISE (missed divergence + no market context)
- **Cycle 2:** Confidence 0.73 (reduced) → REVISE (still needs more adjustment)
- **Cycle 3:** Confidence 0.68 (further reduced) → APPROVE (all issues addressed)

---

## Data Flow

```
                    ┌─────────────────┐
                    │  Orchestrator   │
                    └────────┬────────┘
                             │
              ┌──────────────┼──────────────┐
              │              │              │
              ▼              │              ▼
     ┌────────────────┐     │     ┌────────────────┐
     │  Expert Agent  │     │     │ Validator Agent │
     │   analyze()    │     │     │   validate()   │
     └───────┬────────┘     │     └───────┬────────┘
             │              │             │
             │   expert_analysis_v1.json  │
             ├──────────────────────────▶│
             │              │             │
             │              │   validator_review_v1.json
             │◀─────────────┤─────────────┤
             │              │             │
             │  REVISE? → feedback JSON   │
             │              │             │
             │   expert_analysis_v2.json  │
             ├──────────────────────────▶│
             │              │             │
             │   APPROVE? → return        │
             └──────────────┴─────────────┘
```
