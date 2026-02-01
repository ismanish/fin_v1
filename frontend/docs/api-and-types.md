# API Client & TypeScript Types

> **Files:** `src/services/api.ts` + `src/types/index.ts`
> **Purpose:** Axios-based API client for communicating with the backend, and TypeScript interfaces that mirror the backend's Pydantic models.

---

## API Client (`src/services/api.ts`)

### Axios Instance

```typescript
const api = axios.create({
    baseURL: '/api',
});
```

All requests are relative to `/api`, which in development is proxied by Vite to `http://localhost:8000`.

---

### `startScout(ticker: string, includeResearch: boolean = true)`

**Purpose:** Start a new scouting job.

**Endpoint:** `POST /api/scout`

**Parameters sent as query params:**
- `ticker` — Stock ticker symbol
- `include_research` — Whether to include web research

**Returns:**
```typescript
Promise<{ job_id: string; status: string; ticker: string }>
```

**Implementation:**
```typescript
const res = await api.post('/scout', null, {
    params: { ticker, include_research: includeResearch },
});
return res.data;
```

Note: Body is `null` — parameters are sent as URL query params, not in the request body.

**Example usage:**
```typescript
const result = await startScout('AAPL', true);
console.log(result.job_id);  // "a1b2c3d4-..."
```

---

### `getJobStatus(jobId: string)`

**Purpose:** Get current job status and progress.

**Endpoint:** `GET /api/status/{jobId}`

**Returns:** `Promise<JobStatusResponse>`

**Example usage:**
```typescript
const status = await getJobStatus('a1b2c3d4-...');
console.log(status.progress.percent);  // 60
console.log(status.status);            // "running"
```

---

### `getJobResult(jobId: string)`

**Purpose:** Get completed job results.

**Endpoint:** `GET /api/result/{jobId}`

**Returns:** `Promise<ScoutResult>`

**Example usage:**
```typescript
const result = await getJobResult('a1b2c3d4-...');
console.log(result.expert_analysis.recommendation);  // "BUY"
console.log(result.final_confidence);                 // 0.75
```

---

### `listJobs()`

**Purpose:** List all jobs (most recent first).

**Endpoint:** `GET /api/jobs`

**Returns:** `Promise<JobListItem[]>`

**Example usage:**
```typescript
const jobs = await listJobs();
jobs.forEach(j => console.log(`${j.ticker}: ${j.status}`));
```

---

### `healthCheck()`

**Purpose:** Check if the backend is running.

**Endpoint:** `GET /api/health`

**Returns:** `Promise<{ status: string }>`

**Example usage:**
```typescript
const health = await healthCheck();
console.log(health.status);  // "healthy"
```

---

## TypeScript Types (`src/types/index.ts`)

All interfaces are grouped by domain and correspond to backend Pydantic models.

### Job Types

#### `ProgressInfo`
Maps to: `app.models.schemas.ProgressInfo`

```typescript
interface ProgressInfo {
    current_step: string;          // "vision_analysis"
    steps_completed: string[];     // ["chart_capture"]
    steps_remaining: string[];     // ["research", "expert_analysis", "validation"]
    percent: number;               // 0-100
}
```

#### `JobStatusResponse`
Maps to: `app.models.schemas.JobStatusResponse`

```typescript
interface JobStatusResponse {
    job_id: string;
    status: 'queued' | 'running' | 'completed' | 'failed';
    ticker: string;
    progress: ProgressInfo;
    logs: string[];
    created_at: string;            // ISO timestamp
    updated_at: string;            // ISO timestamp
}
```

#### `JobListItem`
Maps to: the dict returned by `GET /api/jobs`

```typescript
interface JobListItem {
    job_id: string;
    ticker: string;
    status: string;
    percent: number;
    created_at: string;
}
```

---

### Vision Types

#### `Trend`
Maps to: `app.models.schemas.Trend`

```typescript
interface Trend {
    direction: string;       // "BULLISH" | "BEARISH" | "SIDEWAYS"
    structure: string;       // "Higher highs and higher lows"
    strength: string;        // "STRONG" | "MODERATE" | "WEAK"
}
```

#### `KeyLevels`
Maps to: `app.models.schemas.KeyLevels`

```typescript
interface KeyLevels {
    support: number[];       // [185.50, 182.00]
    resistance: number[];    // [192.00, 195.50]
}
```

#### `RSIIndicator`
Maps to: `app.models.schemas.RSIIndicator`

```typescript
interface RSIIndicator {
    value: number;           // 62.5
    condition: string;       // "NEUTRAL" | "OVERBOUGHT" | "OVERSOLD"
    divergence: string;      // "NONE" | "BULLISH" | "BEARISH"
}
```

#### `MACDIndicator`
Maps to: `app.models.schemas.MACDIndicator`

```typescript
interface MACDIndicator {
    histogram: string;       // "POSITIVE" | "NEGATIVE"
    signal_cross: string;    // "BULLISH" | "BEARISH" | "NONE"
    divergence: string;      // "NONE" | "BULLISH" | "BEARISH"
}
```

#### `Indicators`
Maps to: `app.models.schemas.Indicators`

```typescript
interface Indicators {
    ema_alignment: string;   // "BULLISH" | "BEARISH" | "MIXED"
    ema_9: string;           // "above price"
    ema_20: string;          // "below price"
    ema_50: string;
    rsi: RSIIndicator;
    macd: MACDIndicator;
    volume: string;          // "ABOVE_AVERAGE" | "BELOW_AVERAGE" | "AVERAGE"
}
```

#### `VisionAnalysis`
Maps to: `app.models.schemas.VisionAnalysis`

```typescript
interface VisionAnalysis {
    timeframe: string;       // "1D", "1W", "1M", "1Y"
    timestamp: string;
    trend: Trend;
    key_levels: KeyLevels;
    indicators: Indicators;
    patterns: string[];      // ["bull flag", "breakout"]
    observations: string[];
    confidence: number;      // 0.0 - 1.0
}
```

Note: The frontend type does not include `indicators_visible` (present in the backend model).

---

### Expert Types

#### `EntryPlan`
Maps to: `app.models.schemas.EntryPlan`

```typescript
interface EntryPlan {
    trigger: string;
    entry_price: number;
    entry_type: string;      // "LIMIT" | "MARKET" | "STOP"
}
```

#### `StopLoss`
Maps to: `app.models.schemas.StopLoss`

```typescript
interface StopLoss {
    price: number;
    rationale: string;
    risk_percent: number;
}
```

#### `TakeProfit`
Maps to: `app.models.schemas.TakeProfit`

```typescript
interface TakeProfit {
    target_1: { price: number; rationale: string };
    target_2: { price: number; rationale: string };
    risk_reward: string;     // "1:2.1"
}
```

Note: The frontend types `target_1` and `target_2` as concrete `{price, rationale}` objects, while the backend uses `dict[str, Any]`.

#### `EvidenceMapEntry`
Maps to: `app.models.schemas.EvidenceMapEntry`

```typescript
interface EvidenceMapEntry {
    claim: string;
    sources: string[];
    evidence: { source: string; observation: string }[];
}
```

#### `ExpertAnalysis`
Maps to: `app.models.schemas.ExpertAnalysis`

```typescript
interface ExpertAnalysis {
    recommendation: 'BUY' | 'SELL' | 'WAIT';
    confidence: number;
    confidence_rationale: string;
    time_of_trade: string;
    trade_timeframe: string;
    setup_type: string;
    entry_plan: EntryPlan;
    stop_loss: StopLoss;
    take_profit: TakeProfit;
    risk_notes: string[];
    evidence_points: string[];
    decision_trace: string[];
    evidence_map: EvidenceMapEntry[];
}
```

Note: The frontend type does not include `technical_checklist` (present in the backend model). The checklist data is part of the JSON result but is not rendered in the current UI.

---

### Validator Types

#### `ValidationCheck`
Maps to: `app.models.schemas.ValidationCheck`

```typescript
interface ValidationCheck {
    passed: boolean;
    notes: string;
}
```

#### `ValidationChecks`
Maps to: `app.models.schemas.ValidationChecks`

```typescript
interface ValidationChecks {
    logical_consistency: ValidationCheck;
    risk_assessment: ValidationCheck;
    timeframe_alignment: ValidationCheck;
    missed_signals: ValidationCheck;
    bias_detection: ValidationCheck;
    market_context: ValidationCheck;
}
```

Note: The frontend type has 6 checks. The backend has 7 (includes `checklist_coverage`).

#### `ConfidenceAdjustment`
Maps to: `app.models.schemas.ConfidenceAdjustment`

```typescript
interface ConfidenceAdjustment {
    original: number;
    adjusted: number;
    reason: string;
}
```

#### `ValidatorReview`
Maps to: `app.models.schemas.ValidatorReview`

```typescript
interface ValidatorReview {
    status: 'APPROVE' | 'REVISE';
    validation_checks: ValidationChecks;
    issues_found: string[];
    requested_changes: string[];
    risk_flags: string[];
    confidence_adjustment: ConfidenceAdjustment;
    final_amendments: string[];
}
```

---

### Research Types

#### `Headline`
Maps to: `app.models.schemas.Headline`

```typescript
interface Headline {
    title: string;
    date: string;
    source: string;
}
```

#### `ResearchResult`
Maps to: `app.models.schemas.ResearchResult`

```typescript
interface ResearchResult {
    ticker: string;
    search_timestamp: string;
    headlines: Headline[];
    themes: string[];
    sentiment_summary: string;
    sources: string[];
}
```

Note: The frontend type does not include `event_risk` or `disclaimer` (present in the backend model).

---

### Result Types

#### `ScoutResult`
Maps to: `app.models.schemas.ScoutResult`

```typescript
interface ScoutResult {
    job_id: string;
    ticker: string;
    status: string;
    screenshots: Record<string, string>;    // {"1D": "/api/artifacts/..."}
    vision_analyses: VisionAnalysis[];
    research: ResearchResult | null;
    expert_analysis: ExpertAnalysis;
    validator_review: ValidatorReview;
    revision_history: any[];
    final_recommendation: 'BUY' | 'SELL' | 'WAIT';
    final_confidence: number;
    chart_source: string;
    created_at: string;
    completed_at: string;
    disclaimer: string;
}
```
