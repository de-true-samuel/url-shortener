"""Unit tests for application settings and URL normalization (T-1, NFR-3)."""

from pathlib import Path

import pytest
from pydantic import ValidationError

from url_shortener.core.config import Settings


def test_settings_loads_defaults(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """T-1: Settings loads all documented configuration fields with expected defaults."""
    monkeypatch.chdir(tmp_path)
    for key in (
        "APP_ENV",
        "BASE_URL",
        "LOG_LEVEL",
        "DATABASE_URL",
        "REDIS_URL",
        "TEST_DATABASE_URL",
        "TEST_REDIS_URL",
        "CACHE_DEFAULT_TTL_SECONDS",
        "RATE_LIMIT_WINDOW_SECONDS",
        "RATE_LIMIT_ANON_PER_WINDOW",
        "RATE_LIMIT_API_KEY_PER_WINDOW",
        "MAX_URL_LENGTH",
        "BLOCK_PRIVATE_IPS",
        "TRUST_PROXY_HEADERS",
        "TRUSTED_PROXY_HOPS",
        "API_KEY_PEPPER",
    ):
        monkeypatch.delenv(key, raising=False)

    settings = Settings()

    assert settings.app_env == "development"
    assert settings.base_url == "http://localhost:8000"
    assert settings.log_level == "INFO"
    assert (
        settings.database_url
        == "postgresql+psycopg://postgres:postgres@localhost:5434/url_shortener"
    )
    assert settings.redis_url == "redis://localhost:6379/0"
    assert (
        settings.test_database_url
        == "postgresql+psycopg://postgres:postgres@localhost:5434/url_shortener_test"
    )
    assert settings.test_redis_url == "redis://localhost:6379/1"
    assert settings.cache_default_ttl_seconds == 3600
    assert settings.rate_limit_window_seconds == 60
    assert settings.rate_limit_anon_per_window == 10
    assert settings.rate_limit_api_key_per_window == 60
    assert settings.max_url_length == 2048
    assert settings.block_private_ips is True
    assert settings.trust_proxy_headers is False
    assert settings.trusted_proxy_hops == 1
    assert settings.api_key_pepper == ""


@pytest.mark.parametrize(
    ("raw_url", "expected"),
    [
        (
            "postgres://user:pass@db.example.com:5432/app",
            "postgresql+psycopg://user:pass@db.example.com:5432/app",
        ),
        (
            "postgresql://user:pass@db.example.com:5432/app",
            "postgresql+psycopg://user:pass@db.example.com:5432/app",
        ),
        (
            "postgresql+psycopg://user:pass@db.example.com:5432/app",
            "postgresql+psycopg://user:pass@db.example.com:5432/app",
        ),
    ],
)
def test_settings_normalizes_database_url(
    raw_url: str, expected: str, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """T-1: postgres:// and postgresql:// URLs normalize to postgresql+psycopg://."""
    monkeypatch.chdir(tmp_path)
    settings = Settings(database_url=raw_url, test_database_url=raw_url)

    assert settings.database_url == expected
    assert settings.test_database_url == expected


@pytest.mark.parametrize(
    "overrides",
    [
        {"base_url": "http://localhost:8000"},
        {"database_url": "postgresql+psycopg://postgres:postgres@localhost:5434/url_shortener"},
        {"redis_url": "redis://localhost:6379/0"},
        {"base_url": "http://127.0.0.1:8000"},
    ],
)
def test_settings_production_rejects_localhost_defaults(
    overrides: dict[str, str], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """T-1: APP_ENV=production fails fast when core URLs use localhost."""
    monkeypatch.chdir(tmp_path)
    payload: dict[str, str] = {
        "app_env": "production",
        "base_url": "https://sho.rt",
        "database_url": "postgresql+psycopg://app:secret@db.internal:5432/prod",
        "redis_url": "rediss://cache.internal:6379/0",
    }
    payload.update(overrides)

    with pytest.raises(ValidationError):
        Settings.model_validate(payload)


def test_settings_production_accepts_non_localhost_urls(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """T-1: APP_ENV=production succeeds when external URLs are provided."""
    monkeypatch.chdir(tmp_path)
    settings = Settings(
        app_env="production",
        base_url="https://sho.rt/",
        database_url="postgres://app:secret@db.internal:5432/prod",
        redis_url="rediss://cache.internal:6379/0",
    )

    assert settings.base_url == "https://sho.rt"
    assert settings.database_url == "postgresql+psycopg://app:secret@db.internal:5432/prod"
