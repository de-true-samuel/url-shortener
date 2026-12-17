"""Integration tests for POST /api/links URL validation and zero DB writes on error (T-6, FR-2)."""

from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, func, select
from sqlalchemy.orm import Session

from url_shortener.core.config import Settings
from url_shortener.db.models import Link
from url_shortener.main import create_app


@pytest.fixture()
def custom_base_client(
    clean_db: Engine, clean_redis: object, test_settings: Settings
) -> Generator[TestClient]:
    """TestClient configured with BASE_URL=https://sho.rt for distinct loop vs localhost tests."""
    app_settings = test_settings.model_copy(
        update={
            "app_env": "test",
            "base_url": "https://sho.rt",
            "database_url": test_settings.test_database_url,
            "redis_url": test_settings.test_redis_url,
        }
    )
    application = create_app(app_settings)
    with TestClient(application) as test_client:
        yield test_client


@pytest.mark.parametrize(
    ("raw_url", "expected_code"),
    [
        ("", "VALIDATION_ERROR"),
        ("   ", "VALIDATION_ERROR"),
        ("ftp://example.com/file", "INVALID_URL_SCHEME"),
        ("javascript:alert(1)", "INVALID_URL_SCHEME"),
        ("not-a-url", "INVALID_URL"),
        ("https://user:pass@example.com/", "INVALID_URL"),
        ("https://example.com/café", "INVALID_URL"),
        ("https://example.com/" + "a" * 2040, "URL_TOO_LONG"),
        ("http://localhost:8000/test", "FORBIDDEN_TARGET_HOST"),
        ("http://localhost./test", "FORBIDDEN_TARGET_HOST"),
        ("http://127.0.0.1/admin", "FORBIDDEN_TARGET_HOST"),
        ("http://[::1]/admin", "FORBIDDEN_TARGET_HOST"),
        ("http://[::ffff:127.0.0.1]/admin", "FORBIDDEN_TARGET_HOST"),
        ("http://10.0.0.5/internal", "FORBIDDEN_TARGET_HOST"),
        ("http://169.254.169.254/latest/meta-data/", "FORBIDDEN_TARGET_HOST"),
        ("http://192.168.1.1/", "FORBIDDEN_TARGET_HOST"),
        ("https://sho.rt/abc123", "REDIRECT_LOOP_DETECTED"),
        ("https://SHO.RT:443/abc123", "REDIRECT_LOOP_DETECTED"),
        ("https://example.com/has space", "INVALID_URL"),
    ],
)
def test_create_link_rejects_unsafe_urls_and_saves_nothing(
    custom_base_client: TestClient,
    db_session: Session,
    raw_url: str,
    expected_code: str,
) -> None:
    """T-6 / FR-2: Invalid/unsafe target_url returns 422 with exact code and writes 0 DB rows."""
    response = custom_base_client.post("/api/links", json={"target_url": raw_url})

    assert response.status_code == 422
    assert response.json()["error"]["code"] == expected_code
    count = db_session.scalar(select(func.count(Link.id)))
    assert count == 0


def test_create_link_accepts_valid_trimmed_http_and_https_urls(
    custom_base_client: TestClient,
) -> None:
    """T-6 / FR-2: Valid http/https URLs succeed with 201."""
    for url in ("https://example.com/a/b?x=1#top", "  http://Example.COM/Path  "):
        response = custom_base_client.post("/api/links", json={"target_url": url})
        assert response.status_code == 201
        assert response.json()["target_url"] == url.strip()
