from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuration loaded from environment variables."""

    database_url: str = (
        "postgresql+psycopg://sentinelops:sentinelops@localhost:5433/sentinelops"
    )
    health_check_timeout_seconds: float = Field(default=5.0, gt=0, le=30)
    health_check_connect_timeout_seconds: float = Field(default=3.0, gt=0, le=30)
    celery_broker_url: str = "redis://localhost:6380/0"
    scheduler_poll_seconds: int = Field(default=10, ge=5, le=300)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Return one validated settings object per process."""
    return Settings()
