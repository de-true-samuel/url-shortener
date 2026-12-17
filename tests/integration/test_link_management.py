"""Integration tests for owner-scoped GET/DELETE /api/links/{code} (T-12, FR-6, FR-8, NFR-5)."""

import logging
from datetime import UTC, datetime, timedelta

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from redis import Redis
from redis.exceptions import ConnectionError as RedisConnectionError
from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from url_shortener.core.config import Settings
from url_shortener.db.models import Link
from url_shortener.main import create_app
from url_shortener.services.auth import create_api_key, revoke_api_key


class _FailingDeleteRedisClient:
    """Test double simulating a Redis outage during DELETE cache eviction."""

    def eval(self, *_args: object, **_kwargs: object) -> list[int]:
        raise RedisConnectionError("Simulated Redis outage on eval")

    def delete(self, *_keys: str) -> int:
        raise RedisConnectionError("Simulated Redis outage on delete")

    def close(self) -> None:
        return None


def _build_app(test_settings: Settings, *, api_key_limit: int = 20) -> FastAPI:
    return create_app(
        test_settings.model_copy(
            update={
                "app_env": "test",
                "database_url": test_settings.test_database_url,
                "redis_url": test_settings.test_redis_url,
                "api_key_pepper": "",
                "rate_limit_api_key_per_window": api_key_limit,
                "rate_limit_window_seconds": 60,
            }
        )
    )


def test_get_link_inspects_active_and_expired_for_owner_only(
    clean_db: Engine,
    clean_redis: Redis,
    db_session: Session,
    test_settings: Settings,
) -> None:
    """T-12 / FR-6 AC-6.1, AC-6.3, AC-6.4, AC-6.5: Inspect link auth, ownership, and expiry."""
    owner_key, owner_raw = create_api_key(db_session, name="owner")
    _other_key, other_raw = create_api_key(db_session, name="other")
    revoked_key, revoked_raw = create_api_key(db_session, name="revoked")
    revoke_api_key(db_session, key_id=revoked_key.id)

    app = _build_app(test_settings, api_key_limit=10)
    with TestClient(app) as client:
        # Owner link (active)
        created = client.post(
            "/api/links",
            headers={"X-API-Key": owner_raw},
            json={"target_url": "https://example.com/owned", "custom_alias": "MyCode"},
        )
        assert created.status_code == 201

        # Anonymous link (api_key_id IS NULL)
        anon = client.post(
            "/api/links",
            json={"target_url": "https://example.com/anon", "custom_alias": "AnonCode"},
        )
        assert anon.status_code == 201

        # Owner expired link directly in DB
        expired = Link(
            code="ExpOwn",
            target_url="https://example.com/exp-owned",
            expires_at=datetime.now(UTC) - timedelta(seconds=10),
            api_key_id=owner_key.id,
        )
        db_session.add(expired)
        db_session.commit()

        # Owner inspects active link -> 200
        ok = client.get("/api/links/MyCode", headers={"X-API-Key": owner_raw})
        assert ok.status_code == 200
        assert ok.json()["code"] == "MyCode"
        assert ok.json()["is_expired"] is False
        assert "X-RateLimit-Limit" in ok.headers

        # Owner inspects expired link -> 200 with is_expired=true (never 410)
        exp_resp = client.get("/api/links/ExpOwn", headers={"X-API-Key": owner_raw})
        assert exp_resp.status_code == 200
        assert exp_resp.json()["is_expired"] is True

        # Unauthenticated / invalid / revoked -> 401
        for bad_headers in ({}, {"X-API-Key": ""}, {"X-API-Key": revoked_raw}):
            unauth = client.get("/api/links/MyCode", headers=bad_headers)
            assert unauth.status_code == 401
            assert unauth.json()["error"]["code"] == "UNAUTHORIZED"

        # Non-owner key or anonymous link -> 403 FORBIDDEN
        for forbidden_code in ("MyCode", "AnonCode"):
            forbidden = client.get(
                f"/api/links/{forbidden_code}",
                headers={"X-API-Key": other_raw},
            )
            assert forbidden.status_code == 403
            assert forbidden.json()["error"]["code"] == "FORBIDDEN"
            assert "X-RateLimit-Limit" in forbidden.headers

        # Missing or wrong-case code -> 404 LINK_NOT_FOUND
        for missing_code in ("missing-link", "mycode"):
            missing = client.get(f"/api/links/{missing_code}", headers={"X-API-Key": owner_raw})
            assert missing.status_code == 404
            assert missing.json()["error"]["code"] == "LINK_NOT_FOUND"
            assert "X-RateLimit-Limit" in missing.headers


def test_delete_link_removes_db_row_evicts_redis_cache_and_handles_expired(
    clean_db: Engine,
    clean_redis: Redis,
    db_session: Session,
    test_settings: Settings,
) -> None:
    """T-12 / FR-6 AC-6.2, NFR-5: DELETE removes Postgres row, evicts Redis, and 404s redirect."""
    owner_key, owner_raw = create_api_key(db_session, name="owner")
    _other_key, other_raw = create_api_key(db_session, name="other")

    app = _build_app(test_settings, api_key_limit=20)
    with TestClient(app) as client:
        created = client.post(
            "/api/links",
            headers={"X-API-Key": owner_raw},
            json={"target_url": "https://example.com/to-delete", "custom_alias": "DelMe"},
        )
        assert created.status_code == 201

        anon = client.post(
            "/api/links",
            json={"target_url": "https://example.com/anon-keep", "custom_alias": "KeepAnon"},
        )
        assert anon.status_code == 201

        # Prime Redis cache via GET /{code}.
        warm = client.get("/DelMe", follow_redirects=False)
        assert warm.status_code == 302
        assert clean_redis.get("link:DelMe") is not None

        # Unauthenticated DELETE -> 401; non-owner / anonymous DELETE -> 403.
        assert client.delete("/api/links/DelMe").status_code == 401
        assert (
            client.delete("/api/links/DelMe", headers={"X-API-Key": other_raw}).status_code == 403
        )
        assert (
            client.delete("/api/links/KeepAnon", headers={"X-API-Key": owner_raw}).status_code
            == 403
        )
        assert clean_redis.get("link:DelMe") is not None

        # Owner deletes -> 204, row removed, Redis evicted, immediate GET /{code} returns 404.
        deleted = client.delete("/api/links/DelMe", headers={"X-API-Key": owner_raw})
        assert deleted.status_code == 204
        assert deleted.content == b""
        assert "X-RateLimit-Limit" in deleted.headers
        assert clean_redis.get("link:DelMe") is None
        assert (
            db_session.execute(select(Link).where(Link.code == "DelMe")).scalar_one_or_none()
            is None
        )

        after_redirect = client.get("/DelMe", follow_redirects=False)
        assert after_redirect.status_code == 404
        assert after_redirect.json()["error"]["code"] == "LINK_NOT_FOUND"

        # Deleting again returns 404.
        assert (
            client.delete("/api/links/DelMe", headers={"X-API-Key": owner_raw}).status_code == 404
        )

        # Owner can also delete expired links cleanly.
        exp_link = Link(
            code="ExpDel",
            target_url="https://example.com/exp-del",
            expires_at=datetime.now(UTC) - timedelta(seconds=10),
            api_key_id=owner_key.id,
        )
        db_session.add(exp_link)
        db_session.commit()

        exp_delete = client.delete("/api/links/ExpDel", headers={"X-API-Key": owner_raw})
        assert exp_delete.status_code == 204
        assert (
            db_session.execute(select(Link).where(Link.code == "ExpDel")).scalar_one_or_none()
            is None
        )


def test_management_endpoints_enforce_rate_limit_and_redis_delete_fallback(
    clean_db: Engine,
    clean_redis: Redis,
    db_session: Session,
    test_settings: Settings,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """T-12 / FR-6, FR-8: Enforce key rate limit on GET/DELETE and degrade cleanly on Redis down."""
    owner_key, owner_raw = create_api_key(db_session, name="rate-owner")
    db_session.add(
        Link(
            code="RateMe",
            target_url="https://example.com/rate-me",
            api_key_id=owner_key.id,
        )
    )
    db_session.commit()

    app = _build_app(test_settings, api_key_limit=2)
    with TestClient(app) as client:
        r1 = client.get("/api/links/RateMe", headers={"X-API-Key": owner_raw})
        assert r1.status_code == 200
        assert r1.headers["X-RateLimit-Remaining"] == "1"

        r2 = client.get("/api/links/RateMe", headers={"X-API-Key": owner_raw})
        assert r2.status_code == 200
        assert r2.headers["X-RateLimit-Remaining"] == "0"

        blocked_get = client.get("/api/links/RateMe", headers={"X-API-Key": owner_raw})
        assert blocked_get.status_code == 429
        assert blocked_get.json()["error"]["code"] == "RATE_LIMIT_EXCEEDED"

        blocked_delete = client.delete("/api/links/RateMe", headers={"X-API-Key": owner_raw})
        assert blocked_delete.status_code == 429

        # Redis down during DELETE still deletes DB row, returns 204, and logs warning.
        app.state.redis_client = _FailingDeleteRedisClient()
        with caplog.at_level(logging.WARNING):
            resilient_del = client.delete("/api/links/RateMe", headers={"X-API-Key": owner_raw})

        assert resilient_del.status_code == 204
        assert "redis_cache_unavailable" in caplog.text
        db_session.expire_all()
        assert (
            db_session.execute(select(Link).where(Link.code == "RateMe")).scalar_one_or_none()
            is None
        )
