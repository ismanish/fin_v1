"""Site-specific selectors for chart automation."""

# TradingView selectors and configuration
TRADINGVIEW = {
    "base_url": "https://www.tradingview.com/chart/?symbol={ticker}",
    "timeframe_map": {
        "1D": "15",    # 15 minute candles
        "1W": "60",    # 1 hour candles
        "1M": "D",     # daily candles
        "1Y": "W",     # weekly candles
    },
    "range_map": {
        "1D": "1D",
        "1W": "5D",
        "1M": "1M",
        "1Y": "12M",
    },
}

# Yahoo Finance selectors and configuration
YAHOO_FINANCE = {
    "base_url": "https://finance.yahoo.com/chart/{ticker}",
    "timeframe_map": {
        "1D": {"range": "1d", "interval": "15m"},
        "1W": {"range": "5d", "interval": "1h"},
        "1M": {"range": "1mo", "interval": "1d"},
        "1Y": {"range": "1y", "interval": "1wk"},
    },
}

# Finviz configuration
FINVIZ = {
    "chart_url": "https://finviz.com/chart.ashx?t={ticker}&ty=c&ta=1&p={period}&s=l",
    "period_map": {
        "1D": "i15",    # intraday 15m
        "1W": "d",      # daily (closest to 1W)
        "1M": "d",      # daily
        "1Y": "w",      # weekly
    },
}
