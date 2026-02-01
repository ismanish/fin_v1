"""Generate stock charts programmatically from Yahoo Finance data.

Fetches OHLCV data via the Yahoo Finance chart API (with yfinance as fallback),
computes technical indicators (EMA, RSI, MACD) with pure pandas, and renders
professional candlestick charts with mplfinance.

This replaces the fragile browser-screenshot pipeline as the primary chart source.
The existing chart_capture.py is kept as a fallback.
"""

import asyncio
import logging
from datetime import datetime
from pathlib import Path

import httpx
import pandas as pd
import mplfinance as mpf

from app.config import settings
from app.storage.artifacts import artifact_store

logger = logging.getLogger(__name__)

# Map timeframe labels to Yahoo Finance API parameters
TIMEFRAME_MAP = {
    "1D": {"range": "2d", "interval": "15m"},
    "1W": {"range": "7d", "interval": "1h"},
    "1M": {"range": "1mo", "interval": "1d"},
    "1Y": {"range": "1y", "interval": "1wk"},
}

_YAHOO_CHART_URLS = [
    "https://query2.finance.yahoo.com/v8/finance/chart/{ticker}",
    "https://query1.finance.yahoo.com/v8/finance/chart/{ticker}",
]
_USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


def _compute_ema(series: pd.Series, span: int) -> pd.Series:
    """Compute Exponential Moving Average."""
    return series.ewm(span=span, adjust=False).mean()


def _compute_rsi(series: pd.Series, period: int = 14) -> pd.Series:
    """Compute Relative Strength Index."""
    delta = series.diff()
    gain = delta.clip(lower=0).rolling(window=period).mean()
    loss = (-delta.clip(upper=0)).rolling(window=period).mean()
    rs = gain / loss
    return 100 - (100 / (1 + rs))


def _compute_macd(
    series: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9
) -> tuple[pd.Series, pd.Series, pd.Series]:
    """Compute MACD line, signal line, and histogram."""
    ema_fast = series.ewm(span=fast, adjust=False).mean()
    ema_slow = series.ewm(span=slow, adjust=False).mean()
    macd_line = ema_fast - ema_slow
    signal_line = macd_line.ewm(span=signal, adjust=False).mean()
    histogram = macd_line - signal_line
    return macd_line, signal_line, histogram


async def _fetch_ohlcv(ticker: str, range_: str, interval: str) -> pd.DataFrame:
    """Fetch OHLCV data from Yahoo Finance chart API.

    Tries query2 first (less rate-limited), then query1 as fallback.
    """
    params = {"range": range_, "interval": interval}
    last_error = None

    async with httpx.AsyncClient(timeout=15) as client:
        for url_template in _YAHOO_CHART_URLS:
            url = url_template.format(ticker=ticker)
            try:
                resp = await client.get(
                    url, params=params, headers={"User-Agent": _USER_AGENT}
                )
                resp.raise_for_status()
                break
            except httpx.HTTPStatusError as e:
                last_error = e
                logger.debug(f"Yahoo API {url} returned {e.response.status_code}")
                continue
        else:
            raise RuntimeError(
                f"All Yahoo Finance endpoints failed for {ticker}: {last_error}"
            )

    data = resp.json()
    chart_result = data.get("chart", {}).get("result")
    if not chart_result:
        error_msg = data.get("chart", {}).get("error", {}).get("description", "Unknown")
        raise RuntimeError(f"Yahoo Finance API error: {error_msg}")

    result = chart_result[0]
    timestamps = result.get("timestamp")
    if not timestamps:
        raise RuntimeError("No timestamp data in Yahoo Finance response")

    quote = result["indicators"]["quote"][0]

    df = pd.DataFrame(
        {
            "Open": quote["open"],
            "High": quote["high"],
            "Low": quote["low"],
            "Close": quote["close"],
            "Volume": quote["volume"],
        },
        index=pd.DatetimeIndex(
            [datetime.fromtimestamp(ts) for ts in timestamps], name="Date"
        ),
    )

    # Drop rows where all OHLC are None (weekends/holidays in some intervals)
    df.dropna(subset=["Open", "High", "Low", "Close"], how="all", inplace=True)

    if df.empty:
        raise RuntimeError("All rows were NaN after filtering")

    return df


class ChartGeneratorService:
    """Generates stock charts from market data with technical indicators."""

    async def generate_all_timeframes(
        self, job_id: str, ticker: str
    ) -> dict[str, Path]:
        """Generate charts for all configured timeframes.

        Returns dict of timeframe label -> PNG path, matching the same
        interface as ChartCaptureService.capture_all_timeframes().
        """
        screenshots: dict[str, Path] = {}

        for i, tf_config in enumerate(settings.timeframes):
            tf_label = tf_config["label"]
            artifact_store.append_log(
                job_id, f"INFO | Generating {tf_label} chart from market data"
            )
            # Small delay between requests to avoid Yahoo Finance rate limits
            if i > 0:
                await asyncio.sleep(1)
            try:
                path = await self._generate_chart(job_id, ticker, tf_label)
                screenshots[tf_label] = path
                artifact_store.append_log(
                    job_id, f"INFO | {tf_label} chart generated successfully"
                )
            except Exception as e:
                logger.error(f"Failed to generate {tf_label} chart for {ticker}: {e}")
                artifact_store.append_log(
                    job_id, f"ERROR | Failed to generate {tf_label} chart: {e}"
                )
                # Let individual timeframes fail without stopping others

        if not screenshots:
            raise RuntimeError(
                f"Failed to generate any charts for {ticker}"
            )

        return screenshots

    async def _generate_chart(
        self, job_id: str, ticker: str, tf_label: str
    ) -> Path:
        """Fetch data and render a single timeframe chart."""
        params = TIMEFRAME_MAP.get(tf_label)
        if not params:
            raise ValueError(f"Unknown timeframe label: {tf_label}")

        df = await _fetch_ohlcv(ticker, params["range"], params["interval"])

        # Compute indicators
        close = df["Close"]
        ema9 = _compute_ema(close, 9)
        ema20 = _compute_ema(close, 20)
        ema50 = _compute_ema(close, 50)
        rsi = _compute_rsi(close, 14)
        macd_line, signal_line, histogram = _compute_macd(close)

        # Build addplot list
        addplots = [
            # EMA overlays on main panel (panel 0)
            mpf.make_addplot(ema9, color='#2196F3', width=0.8),
            mpf.make_addplot(ema20, color='#FF9800', width=0.8),
            mpf.make_addplot(ema50, color='#F44336', width=0.8),
            # RSI on panel 2 (panel 1 is volume)
            mpf.make_addplot(rsi, panel=2, color='#9C27B0', ylabel='RSI'),
            mpf.make_addplot(
                pd.Series(70, index=df.index), panel=2,
                color='gray', linestyle='dashed', width=0.5,
            ),
            mpf.make_addplot(
                pd.Series(30, index=df.index), panel=2,
                color='gray', linestyle='dashed', width=0.5,
            ),
            # MACD on panel 3
            mpf.make_addplot(macd_line, panel=3, color='#2196F3', ylabel='MACD'),
            mpf.make_addplot(signal_line, panel=3, color='#FF9800'),
            mpf.make_addplot(
                histogram, panel=3, type='bar',
                color='#78909C', secondary_y=False,
            ),
        ]

        # Render chart
        filename = f"{job_id}_{ticker}_{tf_label}.png"
        output_path = artifact_store.screenshots_dir(job_id) / filename

        await asyncio.to_thread(
            self._render_chart, df, addplots, ticker, tf_label, output_path
        )

        logger.info(f"Chart saved: {output_path}")
        return output_path

    @staticmethod
    def _render_chart(
        df: pd.DataFrame,
        addplots: list,
        ticker: str,
        tf_label: str,
        output_path: Path,
    ) -> None:
        """Render the chart to a PNG file (runs in thread)."""
        mpf.plot(
            df,
            type='candle',
            style='charles',
            volume=True,
            addplot=addplots,
            title=f'{ticker} \u2014 {tf_label}',
            figsize=(16, 10),
            savefig=dict(fname=str(output_path), dpi=150, bbox_inches='tight'),
            panel_ratios=(4, 1, 1.5, 1.5),
        )


chart_generator_service = ChartGeneratorService()
