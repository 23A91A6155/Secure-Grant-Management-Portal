"""
Application settings loaded from environment variables and .env file.

Uses pydantic-settings BaseSettings for type-safe configuration with
automatic environment variable parsing and .env file support.
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central application configuration.

    All values can be overridden via environment variables or a `.env` file
    located in the project root.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── Database ──────────────────────────────────────────────────────────
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@db:5432/grantdb"

    # ── JWT / Auth ────────────────────────────────────────────────────────
    JWT_SECRET: str = "change-me-in-production"
    JWT_EXPIRE_MINUTES: int = 60
    JWT_ALGORITHM: str = "HS256"

    # ── Google OAuth2 ─────────────────────────────────────────────────────
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""
    GOOGLE_REDIRECT_URI: str = ""

    # ── Redis ─────────────────────────────────────────────────────────────
    REDIS_URL: str = "redis://cache:6379/0"

    # ── Application ───────────────────────────────────────────────────────
    ENVIRONMENT: str = "development"
    APP_NAME: str = "Grant Management Portal"
    APP_VERSION: str = "1.0.0"
    CORS_ORIGINS: list[str] = ["*"]


@lru_cache
def get_settings() -> Settings:
    """Return a cached :class:`Settings` instance.

    The instance is created once and reused for the lifetime of the process,
    avoiding repeated disk / env reads.
    """
    return Settings()
