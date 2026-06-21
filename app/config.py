from functools import lru_cache
import logging
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Deagles AI"
    host: str = "127.0.0.1"
    port: int = 8000
    debug: bool = False

    allow_paid_models: bool = False
    cache_ttl_seconds: int = 21600
    request_timeout_seconds: int = 45
    per_model_daily_default_limit: int = 200
    log_level: str = "INFO"
    token_budget_fast: int = 2200
    token_budget_balanced: int = 4200
    token_budget_deep: int = 7600
    token_budget_local: int = 5200
    retry_max_attempts: int = 2
    retry_backoff_ms: int = 350
    circuit_breaker_threshold: int = 3
    circuit_breaker_cooldown_seconds: int = 300

    database_path: str = "data/freefusion.db"
    models_config_path: str = "config/models.json"
    log_file_path: str = "data/app.log"

    ollama_base_url: str = "http://localhost:11434"

    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    openrouter_api_key: str | None = None
    openrouter_app_url: str = "http://localhost:8000"
    openrouter_app_name: str = "Deagles AI"

    gemini_base_url: str = "https://generativelanguage.googleapis.com/v1beta"
    gemini_api_key: str | None = None

    hf_token: str | None = None
    hf_home: str | None = None

    telegram_bot_token: str | None = None
    telegram_default_mode: str = "balanced"
    telegram_poll_interval_seconds: int = 2

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @field_validator("debug", "allow_paid_models", mode="before")
    @classmethod
    def normalize_bool(cls, value):
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            normalized = value.strip().lower()
            if normalized in {"1", "true", "yes", "on", "debug", "development"}:
                return True
            if normalized in {"0", "false", "no", "off", "release", "production"}:
                return False
        return value

    @property
    def base_dir(self) -> Path:
        return Path(__file__).resolve().parents[1]

    @property
    def db_file(self) -> Path:
        path = Path(self.database_path)
        return path if path.is_absolute() else self.base_dir / path

    @property
    def models_file(self) -> Path:
        path = Path(self.models_config_path)
        return path if path.is_absolute() else self.base_dir / path

    @property
    def static_dir(self) -> Path:
        return self.base_dir / "app" / "static"

    @property
    def log_file(self) -> Path:
        path = Path(self.log_file_path)
        return path if path.is_absolute() else self.base_dir / path

    def ensure_directories(self) -> None:
        self.db_file.parent.mkdir(parents=True, exist_ok=True)
        self.log_file.parent.mkdir(parents=True, exist_ok=True)

    @field_validator("log_level", mode="before")
    @classmethod
    def normalize_log_level(cls, value):
        if isinstance(value, str):
            normalized = value.strip().upper()
            if normalized in {"CRITICAL", "ERROR", "WARNING", "INFO", "DEBUG", "NOTSET"}:
                return normalized
        return "INFO"


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.ensure_directories()
    return settings
