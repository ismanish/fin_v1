"""Web research module using SerpAPI or Tavily."""

import logging
from datetime import datetime, timezone

from app.config import settings
from app.models.schemas import ResearchResult, Headline, EventRisk
from app.utils.helpers import utc_now

logger = logging.getLogger(__name__)


class ResearchService:
    """Performs web research on tickers using search APIs."""

    def __init__(self):
        self.serpapi_key = settings.effective_serpapi_key
        self.tavily_key = settings.tavily_api_key

    async def research_ticker(self, ticker: str, company_name: str = "") -> ResearchResult:
        """Research a ticker using available search APIs."""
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

            queries = [
                f"{ticker} stock news today",
                f"{ticker} technical analysis",
                f"{ticker} earnings",
            ]
            if company_name:
                queries.append(f"{company_name} latest news")

            all_results = []
            for query in queries:
                try:
                    result = await client.search(
                        query=query,
                        search_depth="basic",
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
                # Extract domain as source
                source = url.split("/")[2] if "/" in url else url
                headlines.append(Headline(
                    title=title,
                    date=r.get("published_date", ""),
                    source=source,
                ))
                sources.add(source)

            # Build summary from content
            content_pieces = [r.get("content", "")[:200] for r in all_results[:5]]
            summary = " | ".join(content_pieces) if content_pieces else "No results found"

            # Extract themes
            themes = self._extract_themes(headlines)

            return ResearchResult(
                ticker=ticker,
                search_timestamp=utc_now(),
                headlines=headlines[:10],
                themes=themes,
                event_risk=EventRisk(),
                sentiment_summary=summary[:500],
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

            queries = [
                f"{ticker} stock news today",
                f"{ticker} technical analysis",
            ]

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

            snippets = [r.get("snippet", "")[:200] for r in all_results[:5]]
            summary = " | ".join(snippets) if snippets else "No results found"
            themes = self._extract_themes(headlines)

            return ResearchResult(
                ticker=ticker,
                search_timestamp=utc_now(),
                headlines=headlines[:10],
                themes=themes,
                event_risk=EventRisk(),
                sentiment_summary=summary[:500],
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

    def _extract_themes(self, headlines: list[Headline]) -> list[str]:
        """Extract common themes from headlines."""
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
