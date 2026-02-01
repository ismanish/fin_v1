# Vision Analyzer

> **File:** `app/services/vision/analyzer.py`
> **Purpose:** Analyzes chart screenshots using GPT-4o's vision capabilities to extract structured technical analysis data including trend direction, indicators, key levels, and chart patterns.
> **Dependencies:** `openai.AsyncOpenAI`, `base64`, `json`, `app.config.settings`, `app.models.schemas.VisionAnalysis`, `app.utils.helpers.utc_now`

---

## System Prompt

The `VISION_SYSTEM_PROMPT` instructs GPT-4o to:

1. **Act as** an expert technical chart analyst
2. **Output ONLY** valid JSON matching the `VisionAnalysis` schema
3. **First determine** whether technical indicators (EMA lines, RSI sub-panel, MACD sub-panel) are actually visible on the chart
4. **If indicators are visible:** Read exact values from the chart
5. **If indicators are NOT visible:** Estimate from price action, candlestick structure, and volume bars. Note estimations in observations.
6. **Be specific** about price levels where possible

The prompt includes the complete JSON schema that maps directly to the `VisionAnalysis` Pydantic model.

---

## Class: VisionAnalyzer

### `__init__(self)`

Sets up the OpenAI async client and model:
```python
self.client = AsyncOpenAI(api_key=settings.openai_api_key)
self.model = settings.openai_model  # default: "gpt-4o"
```

---

### `analyze_screenshot(self, screenshot_path: Path, ticker: str, timeframe: str) -> VisionAnalysis`

**Purpose:** Analyze a single chart screenshot and return structured analysis.

**Parameters:**
- `screenshot_path` — `Path` to the PNG/JPEG screenshot file
- `ticker` — Stock ticker symbol (e.g., `"AAPL"`)
- `timeframe` — Timeframe label (e.g., `"1D"`, `"1W"`)

**Returns:** `VisionAnalysis` — Populated model with extracted data.

**Step-by-step logic:**

1. **Read and encode the image:**
   ```python
   image_data = screenshot_path.read_bytes()
   base64_image = base64.b64encode(image_data).decode("utf-8")
   ```

2. **Determine media type** from file extension (`.png` → `image/png`, else `image/jpeg`)

3. **Build the user prompt:**
   ```
   Analyze this {ticker} stock chart for the {timeframe} timeframe.
   Extract all visible technical analysis data including trend, support/resistance
   levels, indicator readings (EMAs, RSI, MACD), volume analysis, and chart patterns.
   ```

4. **Make the API call:**
   ```python
   response = await self.client.chat.completions.create(
       model=self.model,
       messages=[
           {"role": "system", "content": VISION_SYSTEM_PROMPT},
           {"role": "user", "content": [
               {"type": "text", "text": user_prompt},
               {"type": "image_url", "image_url": {
                   "url": f"data:{media_type};base64,{base64_image}",
                   "detail": "high",
               }},
           ]},
       ],
       max_tokens=2000,
       temperature=0.1,
   )
   ```

   Key settings:
   - `detail: "high"` — Use high-resolution image processing
   - `max_tokens: 2000` — Allow detailed JSON output
   - `temperature: 0.1` — Low temperature for consistent/deterministic output

5. **Parse the response:**
   - Extract content string from `response.choices[0].message.content`
   - Strip whitespace
   - Remove markdown code fences (` ```json ... ``` `) if present
   - Parse as JSON
   - Override `timeframe` and `timestamp` fields
   - Construct and return `VisionAnalysis(**data)`

**Error handling:**

| Error Type | Behavior |
|------------|----------|
| `json.JSONDecodeError` | Returns `VisionAnalysis` with `confidence=0.1` and error in `observations` |
| Any other `Exception` | Returns `VisionAnalysis` with `confidence=0.0` and error in `observations` |

The method never raises — it always returns a `VisionAnalysis` object, even on failure.

---

### `analyze_all_timeframes(self, screenshots: dict[str, Path], ticker: str) -> list[VisionAnalysis]`

**Purpose:** Analyze all timeframe screenshots sequentially.

**Parameters:**
- `screenshots` — `dict[str, Path]` mapping timeframe labels to screenshot paths
- `ticker` — Stock ticker symbol

**Returns:** `list[VisionAnalysis]` — One analysis per timeframe.

**Logic:**
```python
analyses = []
for timeframe, path in screenshots.items():
    analysis = await self.analyze_screenshot(path, ticker, timeframe)
    analyses.append(analysis)
return analyses
```

Analyses are performed **sequentially** (not in parallel) to avoid overwhelming the OpenAI API rate limits.

---

## Module-Level Singleton

```python
vision_analyzer = VisionAnalyzer()
```

---

## Data Flow

```
Screenshot (PNG)
    │
    ▼
base64 encode
    │
    ▼
GPT-4o Vision API
    │ (system prompt + image + user prompt)
    ▼
JSON response
    │
    ▼
Parse & strip markdown fences
    │
    ▼
VisionAnalysis(**data)
    │
    ▼
Saved as vision_{timeframe}.json
```

---

## Example

**Input:** `artifacts/job123/screenshots/job123_AAPL_1D.png`

**Output:**
```json
{
  "timeframe": "1D",
  "timestamp": "2025-01-15T14:35:00+00:00",
  "indicators_visible": true,
  "trend": {
    "direction": "BULLISH",
    "structure": "Higher highs and higher lows, price making impulse moves with shallow pullbacks",
    "strength": "STRONG"
  },
  "key_levels": {
    "support": [185.50, 182.00],
    "resistance": [192.00, 195.50]
  },
  "indicators": {
    "ema_alignment": "BULLISH",
    "ema_9": "above price",
    "ema_20": "above price",
    "ema_50": "below price",
    "rsi": {
      "value": 62,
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
  "patterns": ["bull flag", "ascending channel"],
  "observations": [
    "Price is testing resistance at 192 with expanding volume",
    "EMA 9 providing dynamic support on pullbacks",
    "RSI has room to run before overbought territory"
  ],
  "confidence": 0.78
}
```

---

## Common Failure Modes

| Scenario | Result |
|----------|--------|
| API rate limit exceeded | `confidence=0.0`, error in observations |
| Image too blurry or low quality | Low confidence, vague observations |
| No indicators visible on chart | `indicators_visible=false`, values estimated from price action |
| API returns non-JSON text | `confidence=0.1`, parse error in observations |
| Screenshot is a blank/error page | Very low confidence, observations note the issue |
| Network timeout | `confidence=0.0`, timeout error in observations |
