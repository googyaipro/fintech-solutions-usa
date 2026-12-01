"""Application settings managed via pydantic-settings."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Typed runtime configuration loaded strictly from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: Literal["development", "staging", "production", "test"] = "development"
    app_host: str = "127.0.0.1"
    app_port: int = 8000
    default_locale: Literal["en", "ru", "he"] = "en"

    fintech_api_key: str = Field(default="")
    allowed_origins: str = "http://localhost:5173,http://localhost:8000"

    auth_username: str = "demo"
    auth_password: str = Field(default="demo")
    auth_session_secret: str = ""
    auth_session_ttl_seconds: int = 86_400

    sqlite_db_path: Path = Field(default=PROJECT_ROOT / "storage" / "fintech_solutions_usa.sqlite3")
    locales_dir: Path = Field(default=PROJECT_ROOT / "locales")
    data_dir: Path = Field(default=PROJECT_ROOT / "data")
    frontend_dist_dir: Path = Field(default=PROJECT_ROOT / "frontend" / "dist")
    privacy_policy_path: Path = Field(default=PROJECT_ROOT / "config" / "privacy-policy.json")

    gemini_api_key: str = ""
    gemini_cfo_model: str = "gemini-4-neon"
    gemini_triage_model: str = "gemini-4-hydrogen"

    telegram_bot_token: str = ""
    telegram_chat_id: str = ""
    telegram_webhook_base_url: str = "http://localhost:8000"

    fx_api_url: str = "https://api.frankfurter.dev/v1/latest?from=USD&to=EUR,GBP,CAD,CNY,MXN"
    fx_cache_ttl_seconds: int = 3600
    fed_funds_rate: float = 4.50
    default_us_state: Literal["DE", "WY", "TX", "CA", "NY"] = "DE"

    max_batch_records: int = 10_000
    max_upload_bytes: int = 5 * 1024 * 1024
    idempotency_ttl_seconds: int = 3600

    @property
    def cors_origins(self) -> list[str]:
        """Return clean list of permitted CORS origins."""
        return [origin.strip() for origin in self.allowed_origins.split(",") if origin.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached runtime Settings instance."""
    return Settings()
