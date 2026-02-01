# Pages Reference

> **Files:** `src/pages/HomePage.tsx`, `src/pages/JobStatusPage.tsx`, `src/pages/ResultsPage.tsx`
> **Purpose:** The three main pages of the application — home (input), job status (polling), and results (display).

---

## HomePage (`src/pages/HomePage.tsx`)

> **Route:** `/`
> **Purpose:** Landing page with ticker input form and job history.
> **Dependencies:** `TickerInput`, `Disclaimer`, `startScout`, `listJobs` from API

### State Variables

| Variable | Type | Initial | Purpose |
|----------|------|---------|---------|
| `loading` | `boolean` | `false` | Whether a scout request is in progress |
| `error` | `string` | `""` | Error message from failed scout request |
| `jobs` | `JobListItem[]` | `[]` | Recent job history |

### Hooks

- `useNavigate()` — React Router navigation
- `useEffect(() => { listJobs().then(setJobs) }, [])` — Fetch job history on mount

### `handleSubmit(ticker: string, includeResearch: boolean)`

**Flow:**
1. Set `loading=true`, clear error
2. Call `startScout(ticker, includeResearch)`
3. On success: navigate to `/job/{job_id}`
4. On error: extract error message from `err.response.data.detail` or `err.message`
5. Finally: set `loading=false`

### `statusColor(status: string) -> string`

Helper function that returns a Tailwind color class based on job status:

| Status | Color Class | Visual |
|--------|-------------|--------|
| `completed` | `text-[#00c853]` | Green |
| `failed` | `text-[#ff1744]` | Red |
| `running` | `text-[#2979ff]` | Blue |
| default | `text-[#8b8fa3]` | Gray |

### JSX Structure

```
<div class="min-h-screen bg-[#0f1117]">
  <div class="max-w-4xl mx-auto">

    <!-- Header -->
    <h1>Stock Market Opportunity Scout</h1>
    <p>AI-powered multi-timeframe chart analysis...</p>

    <!-- Scout Input Card -->
    <div class="bg-[#1a1d29] border rounded-lg">
      <TickerInput onSubmit={handleSubmit} loading={loading} />
      {error && <div class="text-[#ff1744]">{error}</div>}
    </div>

    <!-- Disclaimer -->
    <Disclaimer />

    <!-- Job History (if any) -->
    {jobs.length > 0 && (
      <div>
        <h2>Recent Jobs</h2>
        {jobs.slice(0, 10).map(job => (
          <div onClick={() => navigate(...)}>
            <span>{job.ticker}</span>
            <span class={statusColor(job.status)}>{job.status}</span>
            {job.status === 'running' && <progress bar />}
            <span>{new Date(job.created_at).toLocaleString()}</span>
          </div>
        ))}
      </div>
    )}

  </div>
</div>
```

### Navigation Logic

- Clicking a **completed** job → navigates to `/results/{job_id}`
- Clicking a **non-completed** job → navigates to `/job/{job_id}`

---

## JobStatusPage (`src/pages/JobStatusPage.tsx`)

> **Route:** `/job/:jobId`
> **Purpose:** Real-time pipeline progress tracking with auto-navigation on completion.
> **Dependencies:** `ProgressTracker`, `getJobStatus` from API, React Query

### URL Parameters

- `jobId` — From `useParams<{ jobId: string }>()`

### React Query Configuration

```typescript
const { data: status, error } = useQuery({
    queryKey: ['jobStatus', jobId],
    queryFn: () => getJobStatus(jobId!),
    refetchInterval: (query) => {
        const data = query.state.data;
        if (!data) return 2000;
        if (data.status === 'completed' || data.status === 'failed') return false;
        return 2000;
    },
    enabled: !!jobId,
});
```

**Polling behavior:**
- Polls every **2 seconds** while status is `queued` or `running`
- **Stops polling** when status is `completed` or `failed`
- Only enabled when `jobId` is defined

### Auto-Navigation

```typescript
useEffect(() => {
    if (status?.status === 'completed') {
        navigate(`/results/${jobId}`, { replace: true });
    }
}, [status?.status, jobId, navigate]);
```

When the pipeline completes, the page automatically navigates to the results page (using `replace: true` to prevent back-button issues).

### JSX States

**Error state:** Displays error message with "Back to Home" button.

**Failed state:** Displays:
- "Job Failed" heading
- Error logs (with `ERROR` lines highlighted in red)
- "Try Again" button

**Normal state:** Displays:
- "Scouting {ticker}" heading
- Job ID
- `ProgressTracker` component with progress and logs

---

## ResultsPage (`src/pages/ResultsPage.tsx`)

> **Route:** `/results/:jobId`
> **Purpose:** Full analysis results display with all pipeline outputs.
> **Dependencies:** `ChartGallery`, `TradeRecommendation`, `ValidationBadge`, `EvidenceMap`, `Disclaimer`, `getJobResult` from API, React Query

### URL Parameters

- `jobId` — From `useParams<{ jobId: string }>()`

### React Query

```typescript
const { data: result, error, isLoading } = useQuery({
    queryKey: ['jobResult', jobId],
    queryFn: () => getJobResult(jobId!),
    enabled: !!jobId,
});
```

No polling — results are fetched once.

### `handleDownload()`

Creates a JSON file download of the full result:

```typescript
const handleDownload = () => {
    const blob = new Blob([JSON.stringify(result, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `scout_${result.ticker}_${result.job_id.slice(0, 8)}.json`;
    a.click();
    URL.revokeObjectURL(url);
};
```

**Filename pattern:** `scout_AAPL_a1b2c3d4.json`

### JSX States

**Loading:** Centered spinner with "Loading results..." text.

**Error:** Error message with "View Status" and "Home" buttons.

**Success — JSX sections (in order):**

1. **Header** — Ticker, chart source, completion time, "Download Report" button
2. **TradeRecommendation** — Main recommendation card with `analysis` and `finalConfidence`
3. **ValidationBadge** — Validator review display
4. **ChartGallery** — Chart images with vision analysis overlays
5. **EvidenceMap** — Evidence map visualization (conditional: only shown if non-empty)
6. **Research Summary** (conditional: only if `result.research` exists):
   - Sentiment summary text
   - Theme tags
   - Up to 5 headlines with sources
7. **Revision History** (conditional: only shown if more than 1 cycle):
   - Cycle number, validator status (APPROVE green / REVISE yellow)
   - Recommendation and confidence per cycle
8. **Disclaimer** — Legal disclaimer at bottom

### Conditional Rendering

```typescript
// Evidence map only shown if entries exist
{result.expert_analysis.evidence_map?.length > 0 && (<EvidenceMap ... />)}

// Research only shown if data exists
{result.research && (<div>... research summary ...</div>)}

// Revision history only shown if multiple cycles occurred
{result.revision_history.length > 1 && (<div>... revision history ...</div>)}
```
