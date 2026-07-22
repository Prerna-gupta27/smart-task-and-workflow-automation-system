"""
Application configuration using Pydantic BaseSettings.
All values are loaded from environment variables or .env file.
"""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ─── Application ───────────────────────────────────────────
    app_name: str = "STWAS"
    app_version: str = "1.0.0"
    debug: bool = False
    environment: str = "development"

    # ─── Supabase / Database ───────────────────────────────────
    supabase_url: str = ""
    supabase_key: str = ""
    database_url: str = ""          # asyncpg connection string

    # ─── JWT ───────────────────────────────────────────────────
    jwt_secret_key: str = "change-me-in-production-must-be-32-chars"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7

    # ─── Redis ─────────────────────────────────────────────────
    redis_url: str = "redis://localhost:6379/0"
    redis_cache_ttl: int = 300          # seconds

    # ─── Celery ────────────────────────────────────────────────
    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"

    # ─── Email (SMTP) ──────────────────────────────────────────
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    email_from: str = "noreply@stwas.com"
    email_from_name: str = "STWAS System"

    # ─── Pagination ────────────────────────────────────────────
    default_page_size: int = 20
    max_page_size: int = 100


@lru_cache()
def get_settings() -> Settings:
    """Cached settings instance — call get_settings() everywhere."""
    return Settings()


settings = get_settings()
