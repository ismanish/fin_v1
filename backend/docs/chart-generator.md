# Chart Generator Service

> **File:** `app/services/automation/chart_generator.py`
> **Purpose:** Generates professional candlestick charts programmatically by fetching OHLCV data from Yahoo Finance's API, computing technical indicators (EMA, RSI, MACD) with pure pandas, and rendering with mplfinance. Serves as the fallback when browser-based chart capture fails.
> **Dependencies:** `httpx`, `pandas`, `mplfinance`, `asyncio`, `app.config.settings`, `app.storage.artifacts`

---

## Constants

### TIMEFRAME_MAP
Maps timeframe labels to Yahoo Finance API parameters:

| Label | range | interval | Description |
|-------|-------|----------|-------------|
| `1D` | `"2d"` | `"15m"` | 2 days of 15-minute candles |
| `1W` | `"7d"` | `"1h"` | 7 days of 1-hour candles |
| `1M` | `"1mo"` | `"1d"` | 1 month of daily candles |
| `1Y` | `"1y"` | `"1wk"` | 1 year of weekly candles |

### _YAHOO_CHART_URLS
Two Yahoo Finance API endpoints tried in order:
```python
[
    "https://query2.finance.yahoo.com/v8/finance/chart/{ticker}",
    "https://query1.finance.yahoo.com/v8/finance/chart/{ticker}",
]
```
`query2` is tried first as it tends to be less rate-limited.

### _USER_AGENT
Chrome browser user agent string used for API requests to avoid being blocked.

---

## Indicator Computation Functions

### `_compute_ema(series: pd.Series, span: int) -> pd.Series`

**Purpose:** Compute Exponential Moving Average.

**Formula:**
```
EMA_t = Close_t × k + EMA_(t-1) × (1 - k)
where k = 2 / (span + 1)
```

**Implementation:** Uses pandas `ewm(span=span, adjust=False).mean()`.

**Example:**
```python
ema9 = _compute_ema(df["Close"], 9)    # 9-period EMA
ema20 = _compute_ema(df["Close"], 20)  # 20-period EMA
ema50 = _compute_ema(df["Close"], 50)  # 50-period EMA
```

---

### `_compute_rsi(series: pd.Series, period: int = 14) -> pd.Series`

**Purpose:** Compute Relative Strength Index.

**Formula:**
```
delta = Close_t - Close_(t-1)
gain  = rolling_mean(max(delta, 0), period)
loss  = rolling_mean(max(-delta, 0), period)
RS    = gain / loss
RSI   = 100 - (100 / (1 + RS))
```

**Implementation:**
1. Calculate price changes (`diff()`)
2. Separate positive gains (`clip(lower=0)`) and negative losses
3. Compute rolling mean of both over the period window
4. Calculate RS ratio and convert to RSI scale (0-100)

**Example:**
```python
rsi = _compute_rsi(df["Close"], 14)
# Series of values like: [NaN, NaN, ..., 45.2, 48.7, 52.1, 58.3]
```

---

### `_compute_macd(series, fast=12, slow=26, signal=9) -> tuple[pd.Series, pd.Series, pd.Series]`

**Purpose:** Compute MACD line, signal line, and histogram.

**Formula:**
```
MACD Line    = EMA(fast) - EMA(slow)     # 12-period EMA minus 26-period EMA
Signal Line  = EMA(MACD Line, signal)     # 9-period EMA of MACD Line
Histogram    = MACD Line - Signal Line
```

**Returns:** `(macd_line, signal_line, histogram)` — three pandas Series.

**Example:**
```python
macd_line, signal_line, histogram = _compute_macd(df["Close"])
# macd_line:    [-0.5, -0.3, 0.1, 0.4, 0.8]
# signal_line:  [-0.6, -0.5, -0.3, -0.1, 0.2]
# histogram:    [0.1, 0.2, 0.4, 0.5, 0.6]
```

---

## `_fetch_ohlcv(ticker: str, range_: str, interval: str) -> pd.DataFrame`

**Purpose:** Fetch OHLCV data from Yahoo Finance's chart API.

**Parameters:**
- `ticker` — Stock symbol (e.g., `"AAPL"`)
- `range_` — Date range (e.g., `"1mo"`)
- `interval` — Candle interval (e.g., `"1d"`)

**Returns:** pandas DataFrame with columns `Open`, `High`, `Low`, `Close`, `Volume` and a `DatetimeIndex`.

**Step-by-step logic:**
1. Create an `httpx.AsyncClient` with 15-second timeout
2. Try `query2` endpoint first, then `query1` as fallback
3. Send GET request with `range` and `interval` query parameters and User-Agent header
4. Parse JSON response:
   - Extract `chart.result[0]`
   - Get `timestamp` array and `indicators.quote[0]` OHLCV arrays
5. Build DataFrame with `DatetimeIndex` from timestamps
6. Drop rows where all OHLC values are NaN (weekends/holidays)
7. Raise error if resulting DataFrame is empty

**Error handling:**
- HTTP errors: Falls through to next endpoint URL
- No data: Raises `RuntimeError` with the API error message
- All NaN: Raises `RuntimeError("All rows were NaN after filtering")`

**DataFrame structure:**
```
                          Open       High        Low      Close    Volume
Date
2025-01-14 09:30:00    185.50     186.20     185.10     185.90   1234567
2025-01-14 09:45:00    185.90     186.80     185.70     186.50   987654
...
```

---

## Class: ChartGeneratorService

### `generate_all_timeframes(self, job_id: str, ticker: str) -> dict[str, Path]`

**Purpose:** Generate charts for all configured timeframes. Matches the same interface as `ChartCaptureService.capture_all_timeframes()`.

**Parameters:**
- `job_id` — Job identifier for artifact storage
- `ticker` — Stock ticker symbol

**Returns:** `dict[str, Path]` — Maps timeframe labels to PNG file paths.

**Step-by-step logic:**
1. Iterate through `settings.timeframes` sequentially
2. Add 1-second delay between requests to avoid Yahoo rate limits
3. For each timeframe, call `_generate_chart(job_id, ticker, tf_label)`
4. Log success or failure for each timeframe
5. Individual failures don't stop others
6. Raise `RuntimeError` if no charts were generated at all

---

### `_generate_chart(self, job_id: str, ticker: str, tf_label: str) -> Path`

**Purpose:** Fetch data and render a single timeframe chart.

**Pipeline:**
```
Fetch OHLCV → Compute Indicators → Build Addplots → Render Chart
```

**Step-by-step:**
1. Look up API parameters from `TIMEFRAME_MAP`
2. Fetch OHLCV data via `_fetch_ohlcv()`
3. Compute indicators:
   - EMA 9, EMA 20, EMA 50
   - RSI (14-period)
   - MACD line, signal line, histogram
4. Build `addplot` list for mplfinance:
   - **Panel 0 (main):** 3 EMA overlays (blue, orange, red)
   - **Panel 2 (below volume):** RSI line (purple) with 70/30 dashed reference lines
   - **Panel 3:** MACD line (blue), signal line (orange), histogram (gray bars)
5. Determine output path via `artifact_store.screenshots_dir(job_id)`
6. Render chart in a separate thread via `asyncio.to_thread()`

---

### `_render_chart(df, addplots, ticker, tf_label, output_path) -> None` (static)

**Purpose:** Render the chart to a PNG file. Runs in a thread to avoid blocking the async event loop.

**mplfinance configuration:**
| Setting | Value |
|---------|-------|
| `type` | `'candle'` — Candlestick chart |
| `style` | `'charles'` — Dark theme |
| `volume` | `True` — Volume bars on panel 1 |
| `figsize` | `(16, 10)` — Large canvas |
| `dpi` | `150` — High resolution |
| `bbox_inches` | `'tight'` — Trim whitespace |
| `panel_ratios` | `(4, 1, 1.5, 1.5)` — Main : Volume : RSI : MACD |

**Color scheme:**
| Element | Color |
|---------|-------|
| EMA 9 | `#2196F3` (Blue) |
| EMA 20 | `#FF9800` (Orange) |
| EMA 50 | `#F44336` (Red) |
| RSI line | `#9C27B0` (Purple) |
| RSI 70/30 lines | Gray dashed |
| MACD line | `#2196F3` (Blue) |
| MACD signal | `#FF9800` (Orange) |
| MACD histogram | `#78909C` (Blue Grey) |

---

## Module-Level Singleton

```python
chart_generator_service = ChartGeneratorService()
```

---

## Generated vs Browser-Captured Charts

| Aspect | API-Generated | Browser-Captured |
|--------|--------------|-----------------|
| Data source | Yahoo Finance API | TradingView/Yahoo/Finviz web pages |
| Indicators | Computed from raw data | Read from chart UI (if added) |
| Reliability | High (no browser needed) | Lower (depends on site layout) |
| Customization | Full control over styling | Limited by the source site |
| Speed | Fast (~2-3s per chart) | Slower (~5-10s per chart) |
| Accuracy | Precise computed values | Visual approximation by AI |
| Dependencies | httpx + mplfinance | Playwright + Chromium |

---

## Example Output

For `generate_all_timeframes("job123", "AAPL")`:

```
artifacts/job123/screenshots/
├── job123_AAPL_1D.png    # 16x10 chart, 150 DPI, candlestick + EMA + RSI + MACD
├── job123_AAPL_1W.png
├── job123_AAPL_1M.png
└── job123_AAPL_1Y.png
```
