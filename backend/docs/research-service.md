# Research Service

> **File:** `app/services/research/searcher.py`
> **Purpose:** Performs web research on stock tickers using Tavily or SerpAPI search, then uses GPT-4o-mini to extract themes, sentiment summaries, and event risk from the raw search results.
> **Dependencies:** `openai.AsyncOpenAI`, `tavily.AsyncTavilyClient` (optional), `serpapi.GoogleSearch` (optional), `app.config.settings`, `app.models.schemas`

---

## Class: ResearchService

### `__init__(self)`

Sets up API clients from settings:
```python
self.serpapi_key = settings.effective_serpapi_key  # SERPAPI_API_KEY or SERPAPI_KEY
self.tavily_key = settings.tavily_api_key
self.openai_client = AsyncOpenAI(api_key=settings.openai_api_key)
```

**API selection priority:**
1. If `tavily_api_key` is set → use Tavily
2. Else if `serpapi_api_key` or `serpapi_key` is set → use SerpAPI
3. Else → return empty result with "no search API key configured" message

---

### `resolve_company_name(self, ticker: str) -> str`

**Purpose:** Resolve a stock ticker to its full company name using GPT-4o-mini.

**Parameters:**
- `ticker` — Stock ticker symbol (e.g., `"AAPL"`)

**Returns:** Company name string (e.g., `"Apple Inc."`) or empty string on failure.

**API call:**
```python
await self.openai_client.chat.completions.create(
    model="gpt-4o-mini",
    messages=[{
        "role": "user",
        "content": f"What is the full company name for stock ticker {ticker}? Reply with just the company name, nothing else."
    }],
    max_tokens=20,
    temperature=0,
)
```

**Error handling:** Returns `""` on any exception.

---

### `_build_queries(self, ticker: str, company_name: str) -> list[str]`

**Purpose:** Build the set of 5 research queries.

**Returns:**
```python
[
    "{ticker} stock news today",
    "{ticker} technical analysis",
    "{ticker} earnings",
    "{ticker} analyst rating",
    "{company_name} latest news"  # or "{ticker} latest news" if no company name
]
```

---

### `research_ticker(self, ticker: str, company_name: str = "") -> ResearchResult`

**Purpose:** Research a ticker using available search APIs.

**Parameters:**
- `ticker` — Stock ticker symbol
- `company_name` — Optional pre-resolved company name

**Logic:**
1. If `company_name` not provided, call `resolve_company_name()`
2. If `tavily_key` exists → call `_research_tavily()`
3. Else if `serpapi_key` exists → call `_research_serpapi()`
4. Else → return empty `ResearchResult` with warning message

---

### `_research_tavily(self, ticker: str, company_name: str) -> ResearchResult`

**Purpose:** Research using Tavily API.

**Step-by-step:**
1. Create `AsyncTavilyClient` with API key
2. Build 5 queries via `_build_queries()`
3. For each query, search with:
   - `search_depth="advanced"` — More thorough search
   - `max_results=3` — 3 results per query
4. Collect all results, extract headlines and source URLs
5. Pass to `_ai_extract_insights()` for theme/sentiment extraction
6. Return `ResearchResult` with:
   - Up to 15 headlines
   - AI-extracted themes
   - Event risk data
   - Sentiment summary
   - Up to 10 unique source domains

**Error handling:**
- `ImportError` (tavily not installed) → returns error message
- Individual query failures → logged and skipped
- General exceptions → returns error in sentiment_summary

---

### `_research_serpapi(self, ticker: str, company_name: str) -> ResearchResult`

**Purpose:** Research using SerpAPI (Google Search).

**Step-by-step:**
1. Build 5 queries via `_build_queries()`
2. For each query, create `GoogleSearch` with:
   - `q=query`
   - `api_key=self.serpapi_key`
   - `num=5` — 5 results per query
3. Extract `organic_results` from each search response
4. Build headlines from `title`, `source`/`displayed_link`, and `date`
5. Collect snippets (first 300 chars) for AI analysis
6. Pass to `_ai_extract_insights()` with snippets
7. Return `ResearchResult`

**Error handling:** Same pattern as Tavily — `ImportError` for missing package, individual query failures logged, general exceptions caught.

---

### `_ai_extract_insights(self, ticker, company_name, headlines, raw_results, snippets=None) -> tuple[list[str], str, EventRisk]`

**Purpose:** Use GPT-4o-mini to extract themes, sentiment summary, and event risk from research data.

**Parameters:**
- `ticker` — Ticker symbol
- `company_name` — Resolved company name
- `headlines` — List of `Headline` objects
- `raw_results` — Raw search result dicts
- `snippets` — Optional pre-extracted text snippets (used by SerpAPI path)

**Context assembly:**
```
Headlines:
- Apple Reports Record Q4 Revenue
- AAPL: Analysts Raise Price Targets
...

Content excerpts:
- Apple reported revenue of $94.9 billion...
- Multiple analysts have raised their...
```

**Prompt structure:**
```
Analyze these research results about {ticker} ({company_name}) stock and extract:

{context}

Output ONLY valid JSON with this structure:
{
  "themes": ["list of 3-5 key themes"],
  "sentiment_summary": "2-3 sentence summary",
  "event_risk": {
    "next_earnings": "...",
    "upcoming_events": ["..."]
  }
}
```

**API call:** `gpt-4o-mini`, `max_tokens=500`, `temperature=0.1`

**Returns:** `(themes, sentiment_summary, event_risk)` tuple.

**Fallback:** On any failure, falls back to `_extract_themes_keyword()` for keyword-based theme extraction, and joins content snippets as a basic summary.

---

### `_extract_themes_keyword(self, headlines: list[Headline]) -> list[str]`

**Purpose:** Fallback keyword-based theme extraction when AI extraction fails.

**Keyword map:**

| Keyword | Theme |
|---------|-------|
| `earnings`, `revenue`, `profit` | `"earnings"` |
| `upgrade` | `"analyst upgrade"` |
| `downgrade` | `"analyst downgrade"` |
| `buy` | `"bullish sentiment"` |
| `sell` | `"bearish sentiment"` |
| `acquisition`, `merger` | `"M&A"` |
| `layoff` | `"restructuring"` |
| `product`, `launch` | `"product launch"` |
| `partnership` | `"partnership"` |
| `regulation` | `"regulatory"` |
| `lawsuit` | `"legal"` |
| `dividend` | `"dividend"` |
| `buyback` | `"share buyback"` |
| `AI` | `"artificial intelligence"` |
| `growth` | `"growth"` |

**Logic:** Scans all headline titles (case-insensitive) for keywords, maps to themes, returns up to 5 unique themes.

---

## Module-Level Singleton

```python
research_service = ResearchService()
```

---

## Data Flow

```
Ticker
  │
  ├──▶ resolve_company_name() ──▶ GPT-4o-mini ──▶ "Apple Inc."
  │
  ├──▶ _build_queries() ──▶ 5 search queries
  │
  ├──▶ Tavily/SerpAPI ──▶ 15-25 raw results
  │                              │
  │                              ▼
  │                    headlines + content
  │                              │
  │                              ▼
  │                    _ai_extract_insights()
  │                              │
  │                     GPT-4o-mini extraction
  │                              │
  │                              ▼
  │                    themes, sentiment, event_risk
  │
  └──▶ ResearchResult
```

---

## Example: Complete Research Pipeline Output for AAPL

```json
{
  "ticker": "AAPL",
  "search_timestamp": "2025-01-15T14:30:00+00:00",
  "headlines": [
    {"title": "Apple Reports Record Q4 Revenue of $94.9 Billion", "date": "2025-01-14", "source": "reuters.com"},
    {"title": "AAPL Stock: 5 Analysts Raise Price Targets After Earnings", "date": "2025-01-14", "source": "cnbc.com"},
    {"title": "Apple's AI Features Driving iPhone 16 Upgrade Cycle", "date": "2025-01-13", "source": "bloomberg.com"},
    {"title": "Apple Services Revenue Hits New All-Time High", "date": "2025-01-14", "source": "seekingalpha.com"},
    {"title": "Technical Analysis: AAPL Forming Bullish Breakout Pattern", "date": "2025-01-15", "source": "investopedia.com"},
    {"title": "Apple Announces Expanded Partnership with TSMC for 3nm Chips", "date": "2025-01-12", "source": "macrumors.com"}
  ],
  "themes": [
    "earnings beat",
    "analyst upgrade",
    "AI expansion",
    "services growth",
    "partnership"
  ],
  "event_risk": {
    "next_earnings": "2025-04-24",
    "upcoming_events": [
      "WWDC 2025 in June - expected AI feature announcements",
      "iPhone 17 launch expected September 2025",
      "Q2 2025 earnings report April 24"
    ]
  },
  "sentiment_summary": "Market sentiment toward AAPL is strongly positive following a record Q4 earnings beat that exceeded analyst expectations. Multiple analysts have raised price targets, with consensus moving toward $230. The AI integration strategy and accelerating services revenue growth are key bullish catalysts for 2025.",
  "sources": [
    "reuters.com",
    "cnbc.com",
    "bloomberg.com",
    "seekingalpha.com",
    "investopedia.com",
    "macrumors.com"
  ],
  "disclaimer": "Research summary may be incomplete. Verify with primary sources."
}
```
