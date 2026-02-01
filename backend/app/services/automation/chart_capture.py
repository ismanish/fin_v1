"""Browser automation for capturing stock charts with technical indicators."""

import asyncio
import logging
from pathlib import Path

from playwright.async_api import async_playwright, Page, Browser, BrowserContext

from app.config import settings
from app.storage.artifacts import artifact_store

logger = logging.getLogger(__name__)

# TradingView range button text — maps our timeframe labels to the
# range buttons visible at the bottom of the TradingView chart.
# Clicking these buttons changes both the date range AND the candle interval.
TV_RANGE_BUTTON_MAP = {
    "1D": "1D",   # 1-day range → auto-selects small candles (1m/5m/15m)
    "1W": "5D",   # 5-day range → auto-selects 15m/1h candles
    "1M": "1M",   # 1-month range → auto-selects daily candles
    "1Y": "1Y",   # 1-year range → auto-selects weekly candles
}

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

    # ── Group B: Parallel Timeframe Capture ──────────────────────────────
    async def capture_all_timeframes(
        self, job_id: str, ticker: str
    ) -> dict[str, Path]:
        """Capture charts for all configured timeframes in parallel.
        Returns dict of timeframe -> screenshot path."""
        async with async_playwright() as p:
            # Group E: Browser launch args for faster startup
            browser = await p.chromium.launch(
                headless=self.headless,
                args=[
                    "--disable-extensions",
                    "--disable-default-apps",
                    "--no-first-run",
                    "--disable-sync",
                    "--disable-background-networking",
                ],
            )
            context = await browser.new_context(
                viewport={"width": 1920, "height": 1080},
                user_agent=(
                    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/120.0.0.0 Safari/537.36"
                ),
            )

            async def _capture_one(tf_label: str) -> tuple[str, Path | None]:
                artifact_store.append_log(
                    job_id, f"INFO | Capturing {tf_label} chart"
                )
                try:
                    path = await self._capture_with_fallback(
                        context, job_id, ticker, tf_label
                    )
                    artifact_store.append_log(
                        job_id, f"INFO | {tf_label} chart captured successfully"
                    )
                    return (tf_label, path)
                except Exception as e:
                    logger.error(f"Failed to capture {tf_label} for {ticker}: {e}")
                    artifact_store.append_log(
                        job_id, f"ERROR | Failed to capture {tf_label}: {e}"
                    )
                    return (tf_label, None)

            tasks = [_capture_one(tf["label"]) for tf in settings.timeframes]
            results = await asyncio.gather(*tasks)
            screenshots = {label: path for label, path in results if path is not None}

            await browser.close()

        return screenshots

    # ── Group C: Reduce Retries ──────────────────────────────────────────
    async def _capture_with_fallback(
        self, context: BrowserContext, job_id: str, ticker: str, timeframe: str
    ) -> Path:
        """Try primary source, fall back to secondary, then to Finviz static charts."""
        errors = []

        # Try primary source (2 attempts instead of 3)
        for attempt in range(2):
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
                await asyncio.sleep(0.5)

        # Try fallback source (2 attempts instead of 3)
        for attempt in range(2):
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
                await asyncio.sleep(0.5)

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

    # ── Group A: Cut Fixed Waits ─────────────────────────────────────────
    async def _capture_tradingview(
        self, context: BrowserContext, job_id: str, ticker: str, timeframe: str
    ) -> Path:
        """Capture chart from TradingView with correct timeframe and indicators."""
        page = await context.new_page()
        try:
            url = f"https://www.tradingview.com/chart/?symbol={ticker}"
            await page.goto(url, wait_until="domcontentloaded", timeout=self.timeout)
            await page.wait_for_timeout(2000)  # was 5000

            # Dismiss any popups/cookies
            await self._dismiss_tradingview_popups(page)

            # Wait for chart to render
            await page.wait_for_timeout(1500)  # was 3000

            # Click the range button to set the correct timeframe view
            await self._set_tradingview_range(page, timeframe, job_id)

            # Try to add technical indicators (best-effort, non-fatal)
            await self._add_tradingview_indicators(page, job_id)

            # Ensure any open dialogs are closed before screenshotting
            await self._close_tradingview_dialogs(page)
            await page.wait_for_timeout(500)  # was 1000

            # Take screenshot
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

    # ── Group D: Reduce Popup Dismissal Timeouts ─────────────────────────
    async def _dismiss_tradingview_popups(self, page: Page) -> None:
        """Dismiss cookie banners, sign-up prompts, and other popups."""
        for selector in [
            "button:has-text('Accept')",
            "button:has-text('Got it')",
            "button:has-text('OK')",
            "button:has-text('Continue')",
            "[class*='close']",
            "[aria-label='Close']",
        ]:
            try:
                elem = page.locator(selector).first
                if await elem.is_visible(timeout=300):  # was 800
                    await elem.click()
                    await page.wait_for_timeout(200)  # was 500
            except Exception:
                pass

    async def _set_tradingview_range(
        self, page: Page, timeframe: str, job_id: str
    ) -> None:
        """Click the date-range button at the bottom of TradingView to change
        the visible timeframe. This also changes the candle interval automatically."""
        range_text = TV_RANGE_BUTTON_MAP.get(timeframe, "1M")
        clicked = False

        if timeframe == "1D":
            clicked = await self._set_tradingview_interval_keyboard(page, "15")
            if clicked:
                try:
                    btn = page.locator("button:text-is('1D')").last
                    if await btn.is_visible(timeout=1500):
                        await btn.click()
                        await page.wait_for_timeout(1000)  # was 2000
                except Exception:
                    pass
        else:
            for selector_fn in [
                lambda: page.locator(f"button:text-is('{range_text}')").last,
                lambda: page.locator(f"button:has-text('{range_text}')").last,
            ]:
                if clicked:
                    break
                try:
                    btn = selector_fn()
                    if await btn.is_visible(timeout=2000):
                        await btn.click()
                        await page.wait_for_timeout(1500)  # was 3000
                        clicked = True
                        logger.info(f"Clicked range button '{range_text}'")
                except Exception as e:
                    logger.debug(f"Range button click failed for '{range_text}': {e}")

        if clicked:
            artifact_store.append_log(
                job_id, f"INFO | Set TradingView range to {range_text}"
            )
        else:
            artifact_store.append_log(
                job_id, f"WARN | Could not change TradingView range to {range_text}"
            )

    async def _set_tradingview_interval_keyboard(
        self, page: Page, interval: str
    ) -> bool:
        """Change TradingView's candle interval using keyboard input."""
        try:
            chart_area = page.locator("canvas").first
            if await chart_area.is_visible(timeout=1000):
                await chart_area.click()
                await page.wait_for_timeout(200)  # was 300

            for digit in interval:
                await page.keyboard.press(digit)
                await page.wait_for_timeout(50)  # was 100
            await page.keyboard.press("Enter")
            await page.wait_for_timeout(1500)  # was 3000
            logger.info(f"Set interval to {interval} via keyboard")
            return True
        except Exception as e:
            logger.debug(f"Keyboard interval change to {interval} failed: {e}")
            return False

    async def _close_tradingview_dialogs(self, page: Page) -> None:
        """Ensure all TradingView dialogs/popups are closed before screenshotting."""
        for selector in [
            "[class*='dialog'] button[aria-label='Close']",
            "[class*='dialog'] [class*='close']",
            "[class*='modal'] button[aria-label='Close']",
            "button[aria-label='Close']",
        ]:
            try:
                close_btn = page.locator(selector).first
                if await close_btn.is_visible(timeout=500):
                    await close_btn.click()
                    await page.wait_for_timeout(200)  # was 500
            except Exception:
                pass

        # Press Escape multiple times to close any remaining dialogs/menus
        for _ in range(3):
            try:
                await page.keyboard.press("Escape")
                await page.wait_for_timeout(100)  # was 200
            except Exception:
                pass

        # Click on the chart canvas to dismiss any focus from dialogs
        try:
            chart = page.locator("canvas").first
            if await chart.is_visible(timeout=500):
                await chart.click()
                await page.wait_for_timeout(200)  # was 300
        except Exception:
            pass

    # ── Group F: Batch Indicator Dialog ──────────────────────────────────
    async def _add_tradingview_indicators(self, page: Page, job_id: str) -> None:
        """Best-effort attempt to add EMA, RSI, MACD indicators on TradingView.

        Opens the Indicators dialog once, adds all indicators in a single
        session, then closes the dialog once at the end.
        """
        indicators_to_add = [
            "EMA",
            "EMA",
            "EMA",
            "RSI",
            "MACD",
        ]
        added_count = 0

        # Open the indicators dialog once
        dialog_opened = False
        try:
            indicators_btn = page.locator(
                "button:has-text('Indicators'), "
                "[data-name='open-indicators-dialog'], "
                "[id*='header-toolbar-indicators']"
            ).first

            if await indicators_btn.is_visible(timeout=1000):  # was 2000
                await indicators_btn.click()
                await page.wait_for_timeout(500)  # was 1000
                dialog_opened = True
            else:
                # Fallback: try keyboard shortcut "/"
                await page.keyboard.press("/")
                await page.wait_for_timeout(500)  # was 800
                dialog_opened = True
        except Exception as e:
            logger.debug(f"Could not open indicators dialog: {e}")

        if dialog_opened:
            for indicator_name in indicators_to_add:
                try:
                    # Type the indicator name in the search box
                    search_input = page.locator(
                        "input[data-role='search'], "
                        "[class*='input'][placeholder*='Search'], "
                        "input[placeholder*='search'], "
                        "[class*='search'] input, "
                        "input[type='text']"
                    ).first

                    if await search_input.is_visible(timeout=1000):  # was 2000
                        await search_input.fill("")
                        await page.wait_for_timeout(100)  # was 200
                        await search_input.type(indicator_name, delay=50)
                        await page.wait_for_timeout(800)  # was 1500

                        # Click the first matching result
                        result_item = page.locator(
                            "[data-title*='{}'], "
                            "[class*='resultItem'], "
                            "[class*='result']:has-text('{}'), "
                            "[class*='listItem']:has-text('{}')".format(
                                indicator_name, indicator_name, indicator_name
                            )
                        ).first

                        if await result_item.is_visible(timeout=1000):  # was 2000
                            await result_item.click()
                            await page.wait_for_timeout(300)  # was 500
                            added_count += 1

                except Exception as e:
                    logger.debug(f"Could not add indicator {indicator_name}: {e}")

            # Close the dialog once after all indicators are added
            await self._close_tradingview_dialogs(page)

        # Wait for indicators to render
        await page.wait_for_timeout(800)  # was 1500
        artifact_store.append_log(
            job_id,
            f"INFO | Indicator automation: added {added_count}/{len(indicators_to_add)}"
        )

    # ── Group A + D: Yahoo with reduced waits ────────────────────────────
    async def _capture_yahoo(
        self, context: BrowserContext, job_id: str, ticker: str, timeframe: str
    ) -> Path:
        """Capture chart from Yahoo Finance with correct timeframe."""
        page = await context.new_page()
        try:
            yahoo_params = YAHOO_RANGE_MAP.get(timeframe, {"range": "1mo", "interval": "1d"})
            url = (
                f"https://finance.yahoo.com/chart/{ticker}"
                f"?range={yahoo_params['range']}&interval={yahoo_params['interval']}"
            )
            await page.goto(url, wait_until="domcontentloaded", timeout=self.timeout)
            await page.wait_for_timeout(2000)  # was 5000

            # Accept cookies if present (Group D: reduced timeouts)
            for selector in [
                "button:has-text('Accept All')",
                "button:has-text('Accept')",
                "button:has-text('Agree')",
                "[name='agree']",
            ]:
                try:
                    elem = page.locator(selector).first
                    if await elem.is_visible(timeout=500):  # was 1500
                        await elem.click()
                        await page.wait_for_timeout(200)  # was 500
                except Exception:
                    pass

            # Wait for chart area to load
            await page.wait_for_timeout(2000)  # was 4000

            # Fallback: also try clicking the range button in case URL params didn't work
            range_text_map = {
                "1D": "1D",
                "1W": "5D",
                "1M": "1M",
                "1Y": "1Y",
            }
            range_text = range_text_map.get(timeframe, "1M")
            try:
                range_btn = page.locator(f"button:has-text('{range_text}')").first
                if await range_btn.is_visible(timeout=2000):
                    await range_btn.click()
                    await page.wait_for_timeout(1000)  # was 2000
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
