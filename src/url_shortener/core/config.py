"""Application configuration loaded from environment variables."""

from functools import lru_cache
from typing import Literal
from urllib.parse import urlsplit

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


def _normalize_postgres_url(url: str) -> str:
    """Rewrite legacy postgres:// or postgresql:// schemes to psycopg v3."""
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url.removeprefix("postgres://")
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url.removeprefix("postgresql://")
    return url


def _is_local_host(url: str) -> bool:
    """Return True if the URL host points to localhost or loopback."""
    host = (urlsplit(url).hostname or "").lower()
    return host in {"localhost", "127.0.0.1", "::1"} or host.endswith(".localhost")


class Settings(BaseSettings):
    """Typed runtime settings backed by environment variables and .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: Literal["development", "test", "production"] = "development"
    base_url: str = "http://localhost:8000"
    log_level: str = "INFO"

    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5434/url_shortener"
    redis_url: str = "redis://localhost:6379/0"

    test_database_url: str = (
        "postgresql+psycopg://postgres:postgres@localhost:5434/url_shortener_test"
    )
    test_redis_url: str = "redis://localhost:6379/1"

    cache_default_ttl_seconds: int = 3600

    rate_limit_window_seconds: int = 60
    rate_limit_anon_per_window: int = 10
    rate_limit_api_key_per_window: int = 60

    max_url_length: int = 2048
    block_private_ips: bool = True
    trust_proxy_headers: bool = False
    trusted_proxy_hops: int = 1
    api_key_pepper: str = ""

    @field_validator("base_url")
    @classmethod
    def _strip_trailing_slash(cls, value: str) -> str:
        return value.strip().rstrip("/")

    @field_validator("database_url", "test_database_url")
    @classmethod
    def _normalize_db_urls(cls, value: str) -> str:
        return _normalize_postgres_url(value.strip())

    @model_validator(mode="after")
    def _validate_production_urls(self) -> Settings:
        if self.app_env == "production":
            for field_name, value in (
                ("base_url", self.base_url),
                ("database_url", self.database_url),
                ("redis_url", self.redis_url),
            ):
                if _is_local_host(value):
                    raise ValueError(
                        f"{field_name} must not point to localhost when APP_ENV=production"
                    )
        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached Settings instance (override via FastAPI dependency_overrides in tests)."""
    return Settings()
