# Components Reference

> **Directory:** `src/components/`
> **Purpose:** Reusable UI components for the stock scouting interface.

---

## TickerInput (`src/components/TickerInput.tsx`)

> **Purpose:** Form component for entering a stock ticker and toggling research.

### Props Interface

```typescript
interface Props {
    onSubmit: (ticker: string, includeResearch: boolean) => void;
    loading: boolean;
}
```

### State

| Variable | Type | Initial | Purpose |
|----------|------|---------|---------|
| `ticker` | `string` | `""` | Current input value |
| `includeResearch` | `boolean` | `true` | Whether to include web research |

### `handleSubmit(e: React.FormEvent)`

1. Prevents default form submission
2. Validates that `ticker.trim()` is non-empty
3. Calls `onSubmit(ticker.trim().toUpperCase(), includeResearch)`

### UI Elements

- **Text input:** Auto-uppercases input via `onChange`, max 10 chars, placeholder "Enter ticker (e.g., AAPL)"
- **Submit button:** "Run Scout" / spinner "Scouting..." when loading. Disabled when loading or empty input.
- **Checkbox:** "Include web research (news, analyst ratings)" toggle

### Styling
- Dark theme input: `bg-[#1e2130]`, `border-[#2d3148]`, focus: `border-[#2979ff]`
- Blue submit button: `bg-[#2979ff]`, hover: `bg-[#1565c0]`, disabled: `bg-[#2d3148]`

---

## ProgressTracker (`src/components/ProgressTracker.tsx`)

> **Purpose:** Displays pipeline step indicators, progress bar, and live log feed.

### Props Interface

```typescript
interface Props {
    progress: ProgressInfo;
    logs: string[];
    status: string;
}
```

### STEP_LABELS Map

```typescript
const STEP_LABELS: Record<string, string> = {
    chart_capture: 'Chart Capture',
    vision_analysis: 'Vision Analysis',
    research: 'Research',
    expert_analysis: 'Expert Analysis',
    validation: 'Validation',
};
```

### Progress Bar

Animated width transition showing `progress.percent`:
```html
<div class="h-2 bg-[#2979ff] rounded-full transition-all duration-500"
     style={{ width: `${progress.percent}%` }} />
```

### Step Indicators

For each of the 5 steps, displays a colored circle with icon:

| State | Circle Color | Icon | Text Color |
|-------|-------------|------|------------|
| Completed | `bg-[#00c853]` (green) | `✓` | Green |
| Current | `bg-[#2979ff]` (blue, pulsing) | `▶` | White |
| Pending | `bg-[#2d3148]` (gray) | `○` | Gray |

### Live Log Feed

- Shows last 20 log entries in monospace font
- Lines containing `ERROR` are highlighted in red (`text-[#ff1744]`)
- Max height 192px with vertical scroll
- Shows "Waiting for logs..." when empty

---

## ChartGallery (`src/components/ChartGallery.tsx`)

> **Purpose:** Displays chart images in a grid with vision analysis summaries.

### Props Interface

```typescript
interface Props {
    screenshots: Record<string, string>;  // timeframe -> URL
    visionAnalyses: VisionAnalysis[];
}
```

### Constants

```typescript
const TF_ORDER = ['1D', '1W', '1M', '1Y'];
```

Charts are displayed in this order, filtered to only include timeframes with screenshots.

### Layout

**Grid:** `grid-cols-1 md:grid-cols-2` — 1 column on mobile, 2 on medium+ screens.

### Per-Chart Card

Each chart card contains:

1. **Chart image** — `<img>` with lazy loading, timeframe label overlay (top-left, black/70% background)

2. **Trend badge** — Direction + Strength, color-coded:
   | Direction | Color |
   |-----------|-------|
   | BULLISH | `text-[#00c853]` (green) |
   | BEARISH | `text-[#ff1744]` (red) |
   | SIDEWAYS | `text-[#ffd600]` (yellow) |

3. **Indicators grid** — 3-column grid showing:
   - **EMA:** Alignment (BULLISH/BEARISH/MIXED) with matching color
   - **RSI:** Value and condition, red if OVERBOUGHT, green if OVERSOLD
   - **MACD:** Histogram direction, green if POSITIVE, red if NEGATIVE

4. **Key levels** — Support (green) and Resistance (red) price levels (first 2 each)

5. **Patterns** — Blue tag chips for each pattern identified

---

## TradeRecommendation (`src/components/TradeRecommendation.tsx`)

> **Purpose:** Main recommendation card with trade details, confidence meter, and evidence.

### Props Interface

```typescript
interface Props {
    analysis: ExpertAnalysis;
    finalConfidence: number;
}
```

### Recommendation Badge

| Recommendation | Color |
|----------------|-------|
| BUY | `bg-[#00c853]` (green) |
| SELL | `bg-[#ff1744]` (red) |
| WAIT | `bg-[#ffd600] text-black` (yellow) |

### Confidence Meter

Animated progress bar with color based on percentage:

| Range | Color |
|-------|-------|
| >= 70% | `bg-[#00c853]` (green) |
| >= 40% | `bg-[#ffd600]` (yellow) |
| < 40% | `bg-[#ff1744]` (red) |

### Trade Details Grid (2-column)

| Cell | Content |
|------|---------|
| Setup Type | e.g., "BREAKOUT" |
| Timeframe | e.g., "SWING" |
| Entry | Price ($192.50), type (LIMIT), trigger text |
| Timing | e.g., "Next session open" |

### Stop Loss / Take Profit (2-column)

**Stop Loss (red left border):**
- Price in large text
- Rationale
- Risk percentage

**Take Profit (green left border):**
- Target 1: Price + rationale
- Target 2: Price + rationale (conditional)
- Risk/Reward ratio

### Evidence Points
Bulleted list with blue bullet points.

### Decision Trace
Numbered list of decision steps.

### Risk Notes
Red-bordered box with risk warnings.

---

## ValidationBadge (`src/components/ValidationBadge.tsx`)

> **Purpose:** Displays the validator's review with status badge, check results, and adjustments.

### Props Interface

```typescript
interface Props {
    review: ValidatorReview;
}
```

### Status Badge

| Status | Style |
|--------|-------|
| APPROVE | `bg-[#00c853]/20 text-[#00c853]` — Green chip showing "APPROVED" |
| REVISE | `bg-[#ffd600]/20 text-[#ffd600]` — Yellow chip showing "REVISE" |

### Validation Checks Grid (2-column)

Displays 6 checks (note: `checklist_coverage` from the backend's 7th check is not displayed in the frontend):

| Check | Visual |
|-------|--------|
| Passed | Green `✓` |
| Failed | Red `✗` |

Labels: Logical Consistency, Risk Assessment, Timeframe Alignment, Missed Signals, Bias Detection, Market Context

### Confidence Adjustment Display

Shows original → adjusted confidence with reason:
```
78% → 75%
Slight reduction due to upcoming earnings risk
```

### Conditional Sections

- **Issues Found** (yellow heading) — Only shown if `issues_found.length > 0`
- **Risk Flags** (red heading) — Only shown if `risk_flags.length > 0`
- **Final Amendments** — Only shown if `final_amendments.length > 0`

---

## EvidenceMap (`src/components/EvidenceMap.tsx`)

> **Purpose:** Visualizes the claim → source → evidence structure from the expert analysis.

### Props Interface

```typescript
interface Props {
    evidenceMap: EvidenceMapEntry[];
}
```

### Rendering

Returns `null` if `evidenceMap` is empty or undefined.

For each entry:
1. **Claim** — Bold blue text (e.g., "Uptrend intact on higher timeframes")
2. **Sources** — Blue tag chips (e.g., "1M_chart", "1Y_chart")
3. **Evidence list** — Each item shows:
   - Source in yellow brackets: `[1M_chart]`
   - Observation text in gray

### Structure Example

```
Evidence Map
┌──────────────────────────────────────┐
│ Uptrend intact on higher timeframes  │  ← claim (blue)
│ [1M_chart] [1Y_chart]               │  ← source tags (blue chips)
│ [1M_chart] Higher highs pattern      │  ← evidence (yellow + gray)
│ [1Y_chart] Above EMA 50 for 8 months│
└──────────────────────────────────────┘
```

---

## Disclaimer (`src/components/Disclaimer.tsx`)

> **Purpose:** Static legal disclaimer warning users about the educational nature of the tool.

### Content

Yellow-bordered warning box with:
- Warning icon (`!`)
- **DISCLAIMER** heading
- "This application is for EDUCATIONAL and INFORMATIONAL purposes only."
- Bulleted list:
  - Past performance does not guarantee future results
  - AI analysis may contain errors or inaccuracies
  - Always do your own research (DYOR)
  - Consult a licensed financial advisor
  - Trading involves substantial risk of loss

### Styling

- Background: `bg-[#ffd600]/10` (10% yellow)
- Border: `border-[#ffd600]/30` (30% yellow)
- Heading: `text-[#ffd600]` (yellow)
- Body text: `text-[#8b8fa3]` (gray)
