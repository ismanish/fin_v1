import json
from pathlib import Path
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # API Keys
    openai_api_key: str = ""
    openai_model: str = "gpt-4o"
    serpapi_api_key: str | None = None
    serpapi_key: str | None = None  # alternate env var name
    tavily_api_key: str | None = None

    # Browser Automation
    headless_mode: bool = True
    browser_timeout: int = 30000
    chart_source: str = "tradingview"
    fallback_chart_source: str = "yahoo"

    # Backend
    backend_host: str = "0.0.0.0"
    backend_port: int = 8000
    cors_origins: str = '["http://localhost:3000","http://localhost:5173"]'

    # Pipeline
    max_revision_cycles: int = 2
    enable_research: bool = True

    # Storage
    artifacts_dir: str = "./artifacts"

    # Timeframes
    timeframes: list[dict] = [
        {"label": "1D", "candle": "15m", "lookback": "2 days"},
        {"label": "1W", "candle": "1h", "lookback": "7 days"},
        {"label": "1M", "candle": "1d", "lookback": "30 days"},
        {"label": "1Y", "candle": "1w", "lookback": "365 days"},
    ]

    # Indicators
    indicators: list[str] = ["EMA9", "EMA20", "EMA50", "RSI14", "MACD"]

    @property
    def cors_origins_list(self) -> list[str]:
        if isinstance(self.cors_origins, list):
            return self.cors_origins
        return json.loads(self.cors_origins)

    @property
    def effective_serpapi_key(self) -> str | None:
        return self.serpapi_api_key or self.serpapi_key

    @property
    def artifacts_path(self) -> Path:
        return Path(self.artifacts_dir)

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}


# Find .env file - look in backend/ dir, then project root
_backend_dir = Path(__file__).resolve().parent.parent
_project_root = _backend_dir.parent

_env_file = _backend_dir / ".env"
if not _env_file.exists():
    _env_file = _project_root / ".env"

settings = Settings(_env_file=str(_env_file) if _env_file.exists() else ".env")
