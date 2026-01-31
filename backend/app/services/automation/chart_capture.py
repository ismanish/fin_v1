"""Browser automation for capturing stock charts with technical indicators."""

import asyncio
import logging
from pathlib import Path

from playwright.async_api import async_playwright, Page, Browser, BrowserContext

from app.config import settings
from app.storage.artifacts import artifact_store

logger = logging.getLogger(__name__)

# TradingView URL with indicators embedded
TV_CHART_URL = (
    "https://www.tradingview.com/chart/?symbol={ticker}"
)

YAHOO_CHART_URL = "https://finance.yahoo.com/chart/{ticker}"

FINVIZ_CHART_URL = (
    "https://finviz.com/chart.ashx?t={ticker}&ty=c&ta=1&p={period}&s=l"
)

FINVIZ_PERIOD_MAP = {
    "1D": "i15",
    "1W": "d",
    "1M": "d",
    "1Y": "w",
}

YAHOO_RANGE_MAP = {
    "1D": {"range": "1d", "interval": "15m"},
    "1W": {"range": "5d", "interval": "60m"},
    "1M": {"range": "1mo", "interval": "1d"},
    "1Y": {"range": "1y", "interval": "1wk"},
}


class ChartCaptureService:
    """Captures stock chart screenshots using browser automation."""

    def __init__(self):
        self.timeout = settings.browser_timeout
        self.headless = settings.headless_mode
        self.primary_source = settings.chart_source
        self.fallback_source = settings.fallback_chart_source

    async def capture_all_timeframes(
        self, job_id: str, ticker: str
    ) -> dict[str, Path]:
        """Capture charts for all configured timeframes. Returns dict of timeframe -> screenshot path."""
        screenshots: dict[str, Path] = {}
        source_used = self.primary_source

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=self.headless)
            context = await browser.new_context(
                viewport={"width": 1920, "height": 1080},
                user_agent=(
                    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/120.0.0.0 Safari/537.36"
                ),
            )

            for tf_config in settings.timeframes:
                tf_label = tf_config["label"]
                artifact_store.append_log(
                    job_id, f"INFO | Capturing {tf_label} chart from {source_used}"
                )

                try:
                    path = await self._capture_with_fallback(
                        context, job_id, ticker, tf_label
                    )
                    screenshots[tf_label] = path
                    artifact_store.append_log(
                        job_id, f"INFO | {tf_label} chart captured successfully"
                    )
                except Exception as e:
                    logger.error(f"Failed to capture {tf_label} for {ticker}: {e}")
                    artifact_store.append_log(
                        job_id, f"ERROR | Failed to capture {tf_label}: {e}"
                    )

            await browser.close()

        return screenshots

    async def _capture_with_fallback(
        self, context: BrowserContext, job_id: str, ticker: str, timeframe: str
    ) -> Path:
        """Try primary source, fall back to secondary, then to Finviz static charts."""
        errors = []

        # Try primary source
        for attempt in range(3):
            try:
                if self.primary_source == "tradingview":
                    return await self._capture_tradingview(
                        context, job_id, ticker, timeframe
                    )
                else:
                    return await self._capture_yahoo(
                        context, job_id, ticker, timeframe
                    )
            except Exception as e:
                errors.append(f"Primary attempt {attempt + 1}: {e}")
                logger.warning(f"Primary source attempt {attempt + 1} failed: {e}")
                await asyncio.sleep(1)

        # Try fallback source
        for attempt in range(3):
            try:
                if self.fallback_source == "yahoo":
                    return await self._capture_yahoo(
                        context, job_id, ticker, timeframe
                    )
                else:
                    return await self._capture_tradingview(
                        context, job_id, ticker, timeframe
                    )
            except Exception as e:
                errors.append(f"Fallback attempt {attempt + 1}: {e}")
                logger.warning(f"Fallback source attempt {attempt + 1} failed: {e}")
                await asyncio.sleep(1)

        # Last resort: Finviz static chart image
        try:
            return await self._capture_finviz(context, job_id, ticker, timeframe)
        except Exception as e:
            errors.append(f"Finviz fallback: {e}")

        # Save failure artifacts
        page = await context.new_page()
        try:
            screenshot_data = await page.screenshot()
            html = await page.content()
            artifact_store.save_failure_artifacts(
                job_id, screenshot_data, html,
                Exception(f"All capture methods failed: {'; '.join(errors)}")
            )
        finally:
            await page.close()

        raise RuntimeError(
            f"Failed to capture {timeframe} chart for {ticker} after all attempts: "
            f"{'; '.join(errors)}"
        )

    async def _capture_tradingview(
        self, context: BrowserContext, job_id: str, ticker: str, timeframe: str
    ) -> Path:
        """Capture chart from TradingView."""
        page = await context.new_page()
        try:
            url = f"https://www.tradingview.com/chart/?symbol={ticker}"
            await page.goto(url, wait_until="domcontentloaded", timeout=self.timeout)
            await page.wait_for_timeout(5000)

            # Dismiss any popups/cookies
            for selector in [
                "button:has-text('Accept')",
                "button:has-text('Got it')",
                "button:has-text('OK')",
                "[class*='close']",
            ]:
                try:
                    elem = page.locator(selector).first
                    if await elem.is_visible(timeout=1000):
                        await elem.click()
                        await page.wait_for_timeout(500)
                except Exception:
                    pass

            # Wait for chart to render
            await page.wait_for_timeout(3000)

            # Take full page screenshot
            filename = f"{job_id}_{ticker}_{timeframe}.png"
            screenshot_bytes = await page.screenshot(full_page=False)

            path = artifact_store.save_screenshot(job_id, filename, screenshot_bytes)
            return path
        except Exception as e:
            # Save failure artifacts
            try:
                ss = await page.screenshot()
                html = await page.content()
                artifact_store.save_failure_artifacts(job_id, ss, html, e)
            except Exception:
                pass
            raise
        finally:
            await page.close()

    async def _capture_yahoo(
        self, context: BrowserContext, job_id: str, ticker: str, timeframe: str
    ) -> Path:
        """Capture chart from Yahoo Finance."""
        page = await context.new_page()
        try:
            url = f"https://finance.yahoo.com/chart/{ticker}"
            await page.goto(url, wait_until="domcontentloaded", timeout=self.timeout)
            await page.wait_for_timeout(5000)

            # Accept cookies if present
            for selector in [
                "button:has-text('Accept All')",
                "button:has-text('Accept')",
                "button:has-text('Agree')",
                "[name='agree']",
            ]:
                try:
                    elem = page.locator(selector).first
                    if await elem.is_visible(timeout=1500):
                        await elem.click()
                        await page.wait_for_timeout(500)
                except Exception:
                    pass

            # Wait for chart area to load
            await page.wait_for_timeout(4000)

            # Set timeframe by clicking the appropriate range button
            range_text_map = {
                "1D": "1D",
                "1W": "5D",
                "1M": "1M",
                "1Y": "1Y",
            }
            range_text = range_text_map.get(timeframe, "1M")
            try:
                range_btn = page.locator(f"button:has-text('{range_text}')").first
                if await range_btn.is_visible(timeout=3000):
                    await range_btn.click()
                    await page.wait_for_timeout(2000)
            except Exception:
                pass

            filename = f"{job_id}_{ticker}_{timeframe}.png"
            screenshot_bytes = await page.screenshot(full_page=False)
            path = artifact_store.save_screenshot(job_id, filename, screenshot_bytes)
            return path
        except Exception as e:
            try:
                ss = await page.screenshot()
                html = await page.content()
                artifact_store.save_failure_artifacts(job_id, ss, html, e)
            except Exception:
                pass
            raise
        finally:
            await page.close()

    async def _capture_finviz(
        self, context: BrowserContext, job_id: str, ticker: str, timeframe: str
    ) -> Path:
        """Capture chart from Finviz (static chart images - most reliable)."""
        page = await context.new_page()
        try:
            period = FINVIZ_PERIOD_MAP.get(timeframe, "d")
            url = f"https://finviz.com/chart.ashx?t={ticker}&ty=c&ta=1&p={period}&s=l"

            # Finviz serves direct chart images - download it
            response = await page.goto(url, timeout=self.timeout)
            if response and response.ok:
                body = await response.body()
                filename = f"{job_id}_{ticker}_{timeframe}.png"
                path = artifact_store.save_screenshot(job_id, filename, body)
                return path

            # If direct image URL doesn't work, go to the page and screenshot
            url = f"https://finviz.com/quote.ashx?t={ticker}&ty=c&ta=1&p={period}"
            await page.goto(url, wait_until="domcontentloaded", timeout=self.timeout)
            await page.wait_for_timeout(3000)

            filename = f"{job_id}_{ticker}_{timeframe}.png"
            screenshot_bytes = await page.screenshot(full_page=False)
            path = artifact_store.save_screenshot(job_id, filename, screenshot_bytes)
            return path
        except Exception as e:
            try:
                ss = await page.screenshot()
                html = await page.content()
                artifact_store.save_failure_artifacts(job_id, ss, html, e)
            except Exception:
                pass
            raise
        finally:
            await page.close()


chart_capture_service = ChartCaptureService()
