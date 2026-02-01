# Chart Capture Service

> **Files:** `app/services/automation/chart_capture.py` + `app/services/automation/selectors.py`
> **Purpose:** Browser automation service that captures stock chart screenshots from TradingView, Yahoo Finance, and Finviz using Playwright, with a multi-source fallback chain.
> **Dependencies:** `playwright.async_api`, `asyncio`, `app.config.settings`, `app.storage.artifacts`

---

## selectors.py — Site-Specific Configuration

### TRADINGVIEW
```python
TRADINGVIEW = {
    "base_url": "https://www.tradingview.com/chart/?symbol={ticker}",
    "timeframe_map": {
        "1D": "15",    # 15-minute candles
        "1W": "60",    # 1-hour candles
        "1M": "D",     # Daily candles
        "1Y": "W",     # Weekly candles
    },
    "range_map": {
        "1D": "1D",
        "1W": "5D",
        "1M": "1M",
        "1Y": "12M",
    },
}
```

### YAHOO_FINANCE
```python
YAHOO_FINANCE = {
    "base_url": "https://finance.yahoo.com/chart/{ticker}",
    "timeframe_map": {
        "1D": {"range": "1d", "interval": "15m"},
        "1W": {"range": "5d", "interval": "1h"},
        "1M": {"range": "1mo", "interval": "1d"},
        "1Y": {"range": "1y", "interval": "1wk"},
    },
}
```

### FINVIZ
```python
FINVIZ = {
    "chart_url": "https://finviz.com/chart.ashx?t={ticker}&ty=c&ta=1&p={period}&s=l",
    "period_map": {
        "1D": "i15",    # Intraday 15-minute
        "1W": "d",      # Daily
        "1M": "d",      # Daily
        "1Y": "w",      # Weekly
    },
}
```

---

## chart_capture.py — Constants

### TV_RANGE_BUTTON_MAP
Maps internal timeframe labels to TradingView range button text:

| Our Label | TV Button | Effect |
|-----------|-----------|--------|
| `1D` | `"1D"` | 1-day range, auto-selects 1m/5m/15m candles |
| `1W` | `"5D"` | 5-day range, auto-selects 15m/1h candles |
| `1M` | `"1M"` | 1-month range, auto-selects daily candles |
| `1Y` | `"1Y"` | 1-year range, auto-selects weekly candles |

### FINVIZ_PERIOD_MAP
Maps timeframes to Finviz chart period parameters:

| Label | Period | Meaning |
|-------|--------|---------|
| `1D` | `"i15"` | Intraday 15-minute |
| `1W` | `"d"` | Daily |
| `1M` | `"d"` | Daily |
| `1Y` | `"w"` | Weekly |

### YAHOO_RANGE_MAP
Maps timeframes to Yahoo Finance URL parameters:

| Label | range | interval |
|-------|-------|----------|
| `1D` | `"1d"` | `"15m"` |
| `1W` | `"5d"` | `"60m"` |
| `1M` | `"1mo"` | `"1d"` |
| `1Y` | `"1y"` | `"1wk"` |

---

## Class: ChartCaptureService

### `__init__(self)`
Reads configuration from `settings`:
- `self.timeout` — Browser navigation timeout (default: 30000ms)
- `self.headless` — Whether to run headless (default: `True`)
- `self.primary_source` — Primary chart source (default: `"tradingview"`)
- `self.fallback_source` — Fallback chart source (default: `"yahoo"`)

---

### `capture_all_timeframes(self, job_id: str, ticker: str) -> dict[str, Path]`

**Purpose:** Capture charts for all configured timeframes in parallel.

**Parameters:**
- `job_id` — Unique job identifier for artifact storage
- `ticker` — Stock ticker symbol (e.g., `"AAPL"`)

**Returns:** `dict[str, Path]` — Maps timeframe labels to saved screenshot paths.

**Step-by-step logic:**
1. Launch Chromium browser with performance-optimized args:
   - `--disable-extensions`, `--disable-default-apps`, `--no-first-run`, `--disable-sync`, `--disable-background-networking`
2. Create browser context with `1920x1080` viewport and Chrome user agent
3. Define inner `_capture_one(tf_label)` coroutine that:
   - Logs the capture attempt
   - Calls `_capture_with_fallback()` for the timeframe
   - Returns `(label, path)` or `(label, None)` on failure
4. Launch all timeframe captures in parallel using `asyncio.gather()`
5. Filter out failed captures (where path is `None`)
6. Close browser and return results

**Error handling:** Individual timeframe failures don't stop others — they return `None` and are logged.

---

### `_capture_with_fallback(self, context, job_id, ticker, timeframe) -> Path`

**Purpose:** Try primary source, fallback source, then Finviz as last resort.

**Fallback chain diagram:**
```
Primary Source (2 attempts)
    │ fail
    ▼
Fallback Source (2 attempts)
    │ fail
    ▼
Finviz Static Chart (1 attempt)
    │ fail
    ▼
Save failure artifacts → raise RuntimeError
```

**Step-by-step logic:**
1. Try primary source 2 times (0.5s delay between attempts)
2. Try fallback source 2 times (0.5s delay between attempts)
3. Try Finviz static chart once
4. If all fail: take failure screenshot, save page HTML, raise `RuntimeError`

**Error handling:** All errors are collected into an `errors` list. On total failure, all errors are joined into the exception message.

---

### `_capture_tradingview(self, context, job_id, ticker, timeframe) -> Path`

**Purpose:** Capture a chart screenshot from TradingView with correct timeframe and indicators.

**Step-by-step logic:**
1. Open new page
2. Navigate to `https://www.tradingview.com/chart/?symbol={ticker}`
3. Wait 2000ms for initial load
4. Dismiss popups/cookie banners via `_dismiss_tradingview_popups()`
5. Wait 1500ms for chart rendering
6. Set the correct timeframe range via `_set_tradingview_range()`
7. Attempt to add indicators (EMA, RSI, MACD) via `_add_tradingview_indicators()` — best-effort, non-fatal
8. Close any open dialogs via `_close_tradingview_dialogs()`
9. Wait 500ms for final render
10. Take screenshot (viewport only, not full page)
11. Save via `artifact_store.save_screenshot()`
12. Return path

**Error handling:** On failure, saves failure screenshot + page HTML, then re-raises.

---

### `_dismiss_tradingview_popups(self, page: Page) -> None`

**Purpose:** Dismiss cookie banners, sign-up prompts, and other popups.

**Selectors tried (in order):**
1. `button:has-text('Accept')`
2. `button:has-text('Got it')`
3. `button:has-text('OK')`
4. `button:has-text('Continue')`
5. `[class*='close']`
6. `[aria-label='Close']`

Each selector has a 300ms visibility timeout. Failures are silently ignored.

---

### `_set_tradingview_range(self, page, timeframe, job_id) -> None`

**Purpose:** Click the date-range button at the bottom of TradingView to change the visible timeframe.

**Logic for `1D` timeframe:**
1. Use keyboard to set 15-minute interval via `_set_tradingview_interval_keyboard("15")`
2. Then click the `"1D"` range button

**Logic for other timeframes:**
1. Map timeframe to range text (e.g., `"1W"` → `"5D"`)
2. Try `button:text-is('{range_text}')` (exact match, last element)
3. Try `button:has-text('{range_text}')` (partial match, last element)
4. Wait 1500ms after successful click

**Logging:** Logs success/failure to the artifact store.

---

### `_set_tradingview_interval_keyboard(self, page, interval: str) -> bool`

**Purpose:** Change TradingView's candle interval by typing on the keyboard.

**Step-by-step:**
1. Click the chart canvas area to ensure focus
2. Type each digit of the interval string (e.g., `"1"`, `"5"`)
3. Press Enter to confirm
4. Wait 1500ms for chart to update

**Returns:** `True` if successful, `False` on failure.

---

### `_close_tradingview_dialogs(self, page: Page) -> None`

**Purpose:** Ensure all TradingView dialogs/popups are closed before taking a screenshot.

**Steps:**
1. Try closing dialog/modal close buttons (4 selectors)
2. Press Escape 3 times to dismiss any remaining dialogs
3. Click on the chart canvas to dismiss focus

---

### `_add_tradingview_indicators(self, page, job_id) -> None`

**Purpose:** Best-effort attempt to add EMA, RSI, and MACD indicators on TradingView.

**Indicators added:** `["EMA", "EMA", "EMA", "RSI", "MACD"]` (3 EMAs for 9/20/50 periods)

**Step-by-step:**
1. Open the Indicators dialog by:
   - Clicking the "Indicators" button, or
   - Pressing "/" keyboard shortcut
2. For each indicator:
   - Clear and type the indicator name in the search box
   - Wait 800ms for results
   - Click the first matching result
3. Close the dialog once after all indicators added
4. Wait 800ms for indicators to render
5. Log the count of successfully added indicators

**Error handling:** Entirely best-effort. Any failure at any step is silently caught. The chart is captured regardless of whether indicators were added.

---

### `_capture_yahoo(self, context, job_id, ticker, timeframe) -> Path`

**Purpose:** Capture a chart from Yahoo Finance with the correct timeframe.

**Step-by-step:**
1. Open new page
2. Navigate to Yahoo Finance chart URL with range/interval query params
3. Wait 2000ms for load
4. Dismiss cookie consent banners (4 selectors, 500ms timeout each)
5. Wait 2000ms for chart area to load
6. Click range button as fallback if URL params didn't work
7. Take screenshot, save, return path

---

### `_capture_finviz(self, context, job_id, ticker, timeframe) -> Path`

**Purpose:** Capture chart from Finviz — static chart images (most reliable fallback).

**Step-by-step:**
1. Build Finviz chart image URL: `https://finviz.com/chart.ashx?t={ticker}&ty=c&ta=1&p={period}&s=l`
2. Navigate to the URL directly
3. If the response is OK, read the body as raw image bytes and save as PNG
4. If direct image URL fails, navigate to the quote page and take a full page screenshot

---

## Module-Level Singleton

```python
chart_capture_service = ChartCaptureService()
```

Imported by `app/routers/scout.py` to use in the pipeline.

---

## Example: Successful AAPL Capture

For a job with ID `abc123`, capturing AAPL across 4 timeframes produces:

```
artifacts/abc123/screenshots/
├── abc123_AAPL_1D.png    # TradingView 15m candles, 1-day range
├── abc123_AAPL_1W.png    # TradingView 1h candles, 5-day range
├── abc123_AAPL_1M.png    # TradingView daily candles, 1-month range
└── abc123_AAPL_1Y.png    # TradingView weekly candles, 1-year range
```

With log entries:
```
INFO | Capturing 1D chart
INFO | Set TradingView range to 1D
INFO | Indicator automation: added 4/5
INFO | 1D chart captured successfully
INFO | Capturing 1W chart
...
```
