"""Web research module using SerpAPI or Tavily, with AI-powered analysis."""

import json
import logging
from datetime import datetime, timezone

from openai import AsyncOpenAI

from app.config import settings
from app.models.schemas import ResearchResult, Headline, EventRisk
from app.utils.helpers import utc_now

logger = logging.getLogger(__name__)


class ResearchService:
    """Performs web research on tickers using search APIs."""

    def __init__(self):
        self.serpapi_key = settings.effective_serpapi_key
        self.tavily_key = settings.tavily_api_key
        self.openai_client = AsyncOpenAI(api_key=settings.openai_api_key)

    async def resolve_company_name(self, ticker: str) -> str:
        """Resolve a stock ticker to its full company name using GPT-4o-mini."""
        try:
            response = await self.openai_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{
                    "role": "user",
                    "content": (
                        f"What is the full company name for stock ticker {ticker}? "
                        "Reply with just the company name, nothing else."
                    ),
                }],
                max_tokens=20,
                temperature=0,
            )
            name = response.choices[0].message.content.strip()
            logger.info(f"Resolved {ticker} → {name}")
            return name
        except Exception as e:
            logger.warning(f"Could not resolve company name for {ticker}: {e}")
            return ""

    def _build_queries(self, ticker: str, company_name: str) -> list[str]:
        """Build the full set of 5 research queries."""
        queries = [
            f"{ticker} stock news today",
            f"{ticker} technical analysis",
            f"{ticker} earnings",
            f"{ticker} analyst rating",
        ]
        if company_name:
            queries.append(f"{company_name} latest news")
        else:
            queries.append(f"{ticker} latest news")
        return queries

    async def research_ticker(self, ticker: str, company_name: str = "") -> ResearchResult:
        """Research a ticker using available search APIs."""
        # Resolve company name if not provided
        if not company_name:
            company_name = await self.resolve_company_name(ticker)

        if self.tavily_key:
            return await self._research_tavily(ticker, company_name)
        elif self.serpapi_key:
            return await self._research_serpapi(ticker, company_name)
        else:
            logger.warning("No search API key configured, skipping research")
            return ResearchResult(
                ticker=ticker,
                search_timestamp=utc_now(),
                sentiment_summary="Research unavailable - no search API key configured",
            )

    async def _research_tavily(self, ticker: str, company_name: str) -> ResearchResult:
        """Research using Tavily API."""
        try:
            from tavily import AsyncTavilyClient

            client = AsyncTavilyClient(api_key=self.tavily_key)
            queries = self._build_queries(ticker, company_name)

            all_results = []
            for query in queries:
                try:
                    result = await client.search(
                        query=query,
                        search_depth="advanced",
                        max_results=3,
                    )
                    all_results.extend(result.get("results", []))
                except Exception as e:
                    logger.warning(f"Tavily search failed for '{query}': {e}")

            headlines = []
            sources = set()
            for r in all_results:
                title = r.get("title", "")
                url = r.get("url", "")
                source = url.split("/")[2] if "/" in url else url
                headlines.append(Headline(
                    title=title,
                    date=r.get("published_date", ""),
                    source=source,
                ))
                sources.add(source)

            # Use AI to extract themes and generate sentiment summary
            themes, sentiment_summary, event_risk = await self._ai_extract_insights(
                ticker, company_name, headlines, all_results
            )

            return ResearchResult(
                ticker=ticker,
                search_timestamp=utc_now(),
                headlines=headlines[:15],
                themes=themes,
                event_risk=event_risk,
                sentiment_summary=sentiment_summary,
                sources=list(sources)[:10],
            )

        except ImportError:
            logger.error("tavily-python not installed")
            return ResearchResult(
                ticker=ticker,
                search_timestamp=utc_now(),
                sentiment_summary="Tavily client not installed",
            )
        except Exception as e:
            logger.error(f"Tavily research failed: {e}")
            return ResearchResult(
                ticker=ticker,
                search_timestamp=utc_now(),
                sentiment_summary=f"Research failed: {e}",
            )

    async def _research_serpapi(self, ticker: str, company_name: str) -> ResearchResult:
        """Research using SerpAPI."""
        try:
            from serpapi import GoogleSearch

            queries = self._build_queries(ticker, company_name)

            all_results = []
            for query in queries:
                try:
                    search = GoogleSearch({
                        "q": query,
                        "api_key": self.serpapi_key,
                        "num": 5,
                    })
                    results = search.get_dict()
                    organic = results.get("organic_results", [])
                    all_results.extend(organic)
                except Exception as e:
                    logger.warning(f"SerpAPI search failed for '{query}': {e}")

            headlines = []
            sources = set()
            for r in all_results:
                title = r.get("title", "")
                source = r.get("source", r.get("displayed_link", ""))
                headlines.append(Headline(
                    title=title,
                    date=r.get("date", ""),
                    source=source,
                ))
                sources.add(source)

            # Use AI to extract themes and generate sentiment summary
            snippets = [r.get("snippet", "")[:300] for r in all_results]
            themes, sentiment_summary, event_risk = await self._ai_extract_insights(
                ticker, company_name, headlines, all_results, snippets=snippets
            )

            return ResearchResult(
                ticker=ticker,
                search_timestamp=utc_now(),
                headlines=headlines[:15],
                themes=themes,
                event_risk=event_risk,
                sentiment_summary=sentiment_summary,
                sources=list(sources)[:10],
            )

        except ImportError:
            logger.error("google-search-results not installed")
            return ResearchResult(
                ticker=ticker,
                search_timestamp=utc_now(),
                sentiment_summary="SerpAPI client not installed",
            )
        except Exception as e:
            logger.error(f"SerpAPI research failed: {e}")
            return ResearchResult(
                ticker=ticker,
                search_timestamp=utc_now(),
                sentiment_summary=f"Research failed: {e}",
            )

    async def _ai_extract_insights(
        self,
        ticker: str,
        company_name: str,
        headlines: list[Headline],
        raw_results: list[dict],
        snippets: list[str] | None = None,
    ) -> tuple[list[str], str, EventRisk]:
        """Use GPT-4o-mini to extract themes, sentiment summary, and event risk from research data."""
        # Build context from headlines and content
        headline_texts = [h.title for h in headlines if h.title]
        if snippets:
            content_texts = snippets
        else:
            content_texts = [r.get("content", "")[:300] for r in raw_results if r.get("content")]

        context = (
            f"Headlines:\n" + "\n".join(f"- {h}" for h in headline_texts[:20]) + "\n\n"
            f"Content excerpts:\n" + "\n".join(f"- {c}" for c in content_texts[:10])
        )

        display_name = f"{ticker}" + (f" ({company_name})" if company_name else "")

        prompt = f"""Analyze these research results about {display_name} stock and extract:

{context}

Output ONLY valid JSON with this structure:
{{
  "themes": ["list of 3-5 key themes, e.g. 'earnings beat', 'analyst upgrade', 'AI expansion'"],
  "sentiment_summary": "2-3 sentence summary of overall market sentiment toward this stock",
  "event_risk": {{
    "next_earnings": "upcoming earnings date if mentioned, or empty string",
    "upcoming_events": ["list of upcoming events that could impact the stock"]
  }}
}}"""

        try:
            response = await self.openai_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=500,
                temperature=0.1,
            )
            content = response.choices[0].message.content or "{}"
            content = content.strip()
            if content.startswith("```"):
                lines = content.split("\n")
                lines = [l for l in lines if not l.strip().startswith("```")]
                content = "\n".join(lines)

            data = json.loads(content)
            themes = data.get("themes", [])[:5]
            sentiment_summary = data.get("sentiment_summary", "")[:500]
            event_data = data.get("event_risk", {})
            event_risk = EventRisk(
                next_earnings=event_data.get("next_earnings", ""),
                upcoming_events=event_data.get("upcoming_events", []),
            )
            return themes, sentiment_summary, event_risk

        except Exception as e:
            logger.warning(f"AI insight extraction failed, falling back to keyword themes: {e}")
            themes = self._extract_themes_keyword(headlines)
            content_pieces = [r.get("content", r.get("snippet", ""))[:200] for r in raw_results[:5]]
            summary = " | ".join(content_pieces) if content_pieces else "No results found"
            return themes, summary[:500], EventRisk()

    def _extract_themes_keyword(self, headlines: list[Headline]) -> list[str]:
        """Fallback keyword-based theme extraction."""
        themes = set()
        keyword_map = {
            "earnings": "earnings",
            "revenue": "earnings",
            "profit": "earnings",
            "upgrade": "analyst upgrade",
            "downgrade": "analyst downgrade",
            "buy": "bullish sentiment",
            "sell": "bearish sentiment",
            "acquisition": "M&A",
            "merger": "M&A",
            "layoff": "restructuring",
            "product": "product launch",
            "launch": "product launch",
            "partnership": "partnership",
            "regulation": "regulatory",
            "lawsuit": "legal",
            "dividend": "dividend",
            "buyback": "share buyback",
            "AI": "artificial intelligence",
            "growth": "growth",
        }
        for h in headlines:
            title_lower = h.title.lower()
            for keyword, theme in keyword_map.items():
                if keyword.lower() in title_lower:
                    themes.add(theme)
        return list(themes)[:5]


research_service = ResearchService()
