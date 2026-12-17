"""Integration tests for POST /api/links and GET /{code} walking skeleton (T-5, FR-1, FR-5)."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from url_shortener.core.config import Settings
from url_shortener.db.models import Link
from url_shortener.main import create_app


def test_create_link_and_redirect_happy_path(client: TestClient, db_session: Session) -> None:
    """T-5 / FR-1 AC-1.1 / FR-5: Create short link in Postgres and redirect with 302."""
    target = "https://example.com/articles/python-caching?ref=1"
    create_resp = client.post("/api/links", json={"target_url": target})

    assert create_resp.status_code == 201
    body = create_resp.json()
    assert body["code"] == "4c92"
    assert body["short_url"] == "http://localhost:8000/4c92"
    assert body["target_url"] == target
    assert body["expires_at"] is None
    assert body["is_expired"] is False
    parsed_created_at = datetime.fromisoformat(body["created_at"])
    assert parsed_created_at.tzinfo is not None

    row = db_session.execute(select(Link).where(Link.code == "4c92")).scalar_one()
    assert row.target_url == target
    assert row.api_key_id is None

    redirect_resp = client.get(f"/{body['code']}", follow_redirects=False)
    assert redirect_resp.status_code == 302
    assert redirect_resp.headers["location"] == target
    assert redirect_resp.headers["cache-control"] == "no-store"


def test_create_link_strips_whitespace_and_rejects_unknown_fields(client: TestClient) -> None:
    """T-5 / FR-1 AC-1.3: Whitespace is trimmed and extra JSON fields return 422."""
    trimmed_resp = client.post(
        "/api/links",
        json={"target_url": "  https://example.com/path  "},
    )
    assert trimmed_resp.status_code == 201
    assert trimmed_resp.json()["target_url"] == "https://example.com/path"

    extra_resp = client.post(
        "/api/links",
        json={"target_url": "https://example.com/path", "unexpected": "nope"},
    )
    assert extra_resp.status_code == 422
    assert extra_resp.json()["error"]["code"] == "VALIDATION_ERROR"


def test_redirect_unknown_and_wrong_case_code_returns_404(client: TestClient) -> None:
    """T-5 / FR-5 AC-5.3: Unknown codes and mismatched case return 404 LINK_NOT_FOUND."""
    create_resp = client.post("/api/links", json={"target_url": "https://example.com/case"})
    assert create_resp.status_code == 201
    code = create_resp.json()["code"]
    assert code == "4c92"

    wrong_case_resp = client.get(f"/{code.upper()}", follow_redirects=False)
    assert wrong_case_resp.status_code == 404
    assert wrong_case_resp.json()["error"]["code"] == "LINK_NOT_FOUND"

    missing_resp = client.get("/doesnotexist", follow_redirects=False)
    assert missing_resp.status_code == 404
    assert missing_resp.json()["error"]["code"] == "LINK_NOT_FOUND"


def test_redirect_route_does_not_shadow_core_endpoints(client: TestClient) -> None:
    """T-5: GET /{code} is mounted last and never shadows /health, /docs, or /openapi.json."""
    assert client.get("/health").status_code == 200
    assert client.get("/docs").status_code == 200
    assert client.get("/openapi.json").status_code == 200


def test_concurrent_link_creation_produces_unique_codes(
    clean_db: object, clean_redis: object, test_settings: Settings
) -> None:
    """T-5 / FR-1 AC-1.4: Concurrent POST /api/links calls produce zero colliding codes."""
    app_settings = test_settings.model_copy(
        update={
            "app_env": "test",
            "database_url": test_settings.test_database_url,
            "redis_url": test_settings.test_redis_url,
            "rate_limit_anon_per_window": 100,
        }
    )
    application = create_app(app_settings)

    with TestClient(application) as local_client:

        def _create(idx: int) -> str:
            resp = local_client.post(
                "/api/links",
                json={"target_url": f"https://example.com/concurrent/{idx}"},
            )
            assert resp.status_code == 201
            return str(resp.json()["code"])

        with ThreadPoolExecutor(max_workers=8) as pool:
            codes = list(pool.map(_create, range(16)))

    assert len(codes) == 16
    assert len(set(codes)) == 16
