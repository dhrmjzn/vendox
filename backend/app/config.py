import logging
import secrets
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional

logger = logging.getLogger(__name__)


class Settings(BaseSettings):
    APP_ENV: str = "development"
    LOG_LEVEL: str = "INFO"

    # Supabase / Postgres Settings
    SUPABASE_URL: Optional[str] = None
    SUPABASE_ANON_KEY: Optional[str] = None
    SUPABASE_SERVICE_ROLE_KEY: Optional[str] = None
    DATABASE_URL: str = "sqlite+aiosqlite:///./samvadzone_local.db"

    # LLM Provider
    ANTHROPIC_API_KEY: Optional[str] = None
    ANTHROPIC_MODEL: str = "claude-sonnet-4-5"
    GEMINI_API_KEY: Optional[str] = None

    # JWT Secret. No default is baked into source: a signing secret that ships
    # in a public repo lets anyone forge committee/vendor tokens. Set JWT_SECRET
    # in the environment for a deployment where sessions must survive a restart;
    # otherwise a random secret is generated per-process below.
    JWT_SECRET: Optional[str] = None
    JWT_ALGORITHM: str = "HS256"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()

if not settings.JWT_SECRET:
    settings.JWT_SECRET = secrets.token_hex(32)
    logger.warning(
        "JWT_SECRET is not set; generated a random per-process secret. "
        "Tokens issued before a restart will stop verifying. Set JWT_SECRET "
        "in the environment for deployments where sessions must persist."
    )
