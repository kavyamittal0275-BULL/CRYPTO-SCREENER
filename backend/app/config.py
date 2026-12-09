"""Backend configuration loaded via environment variables."""

from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings for the Quantitative Breakout Screener."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "CryptoQuant Breakout Screener"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False

    # TimescaleDB / PostgreSQL
    DATABASE_URL: str = (
        "postgresql+asyncpg://quantuser:quantpass_change_me@localhost:5432/crypto_quant"
    )
    SYNC_DATABASE_URL: str = (
        "postgresql+psycopg2://quantuser:quantpass_change_me@localhost:5432/crypto_quant"
    )

    # Redis & Celery
    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/1"

    # Gemini API
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"

    # Multi-Exchange Ingestion
    ENABLED_EXCHANGES: List[str] = ["binance", "bybit", "coinbase", "kraken"]
    TIMEFRAMES: List[str] = ["4h", "1d", "3d"]
    MIN_24H_QUOTE_VOLUME_USD: float = 2_000_000.0
    MAX_SCAN_PAIRS: int = 1200
    TOP_CANDIDATES_LIMIT: int = 20
    WATCHLIST_LIMIT: int = 10
    EXCHANGE_CONCURRENCY: int = 12

    # Horizon Target Definitions (First-Passage Barriers)
    HORIZON_7D_UP_PCT: float = 0.12
    HORIZON_7D_DOWN_PCT: float = -0.06
    HORIZON_15D_UP_PCT: float = 0.25
    HORIZON_15D_DOWN_PCT: float = -0.10

    # Confluence Weighting: ML (50%) + Tech (30%) + Deriv/Vol (20%)
    WEIGHT_ML: float = 0.50
    WEIGHT_TECH: float = 0.30
    WEIGHT_DERIV: float = 0.20

    # Model Artifacts Directory
    MODEL_ARTIFACT_DIR: str = "artifacts/models"


@lru_cache
def get_settings() -> Settings:
    return Settings()
