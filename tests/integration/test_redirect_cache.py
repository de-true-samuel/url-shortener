"""Integration tests for Redis cache-aside redirects and fallback (T-9, FR-5, NFR-1, NFR-4)."""

import json
import logging
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from redis import Redis
from redis.exceptions import ConnectionError as RedisConnectionError
from sqlalchemy import Engine, event
from sqlalchemy.orm import Session

from url_shortener.db.models import Link


class _FailingRedisClient:
    """Test double simulating a Redis outage on get/set/delete."""

    def get(self, _key: str) -> str | None:
        raise RedisConnectionError("Simulated Redis outage on GET")

    def set(self, _key: str, _value: str, ex: int | None = None) -> bool:
        raise RedisConnectionError("Simulated Redis outage on SET")

    def delete(self, *_keys: str) -> int:
        raise RedisConnectionError("Simulated Redis outage on DELETE")

    def ping(self) -> bool:
        raise RedisConnectionError("Simulated Redis outage on PING")


def test_redirect_cache_miss_populates_redis_and_hit_executes_zero_sql(
    client: TestClient,
    app_with_state: FastAPI,
    clean_redis: Redis,
) -> None:
    """T-9 / FR-5 AC-5.1, AC-5.2: Miss populates Redis; repeat hit runs zero SQL queries."""
    create_resp = client.post(
        "/api/links",
        json={"target_url": "https://example.com/cached-target"},
    )
    assert create_resp.status_code == 201
    code = create_resp.json()["code"]
    assert clean_redis.get(f"link:{code}") is None

    db_engine: Engine = app_with_state.state.db_engine
    sql_count = 0

    def count_queries(
        _conn: Any,
        _cursor: Any,
        _statement: str,
        _parameters: Any,
        _context: Any,
        _executemany: bool,
    ) -> None:
        nonlocal sql_count
        sql_count += 1

    event.listen(db_engine, "before_cursor_execute", count_queries)
    try:
        # Cache miss: queries Postgres and populates Redis.
        miss_resp = client.get(f"/{code}", follow_redirects=False)
        assert miss_resp.status_code == 302
        assert miss_resp.headers["location"] == "https://example.com/cached-target"
        assert miss_resp.headers["cache-control"] == "no-store"
        assert sql_count >= 1
        assert clean_redis.get(f"link:{code}") is not None
        assert 0 < clean_redis.ttl(f"link:{code}") <= 3600

        # Cache hit: zero SQL queries executed.
        sql_count = 0
        hit_resp = client.get(f"/{code}", follow_redirects=False)
        assert hit_resp.status_code == 302
        assert hit_resp.headers["location"] == "https://example.com/cached-target"
        assert hit_resp.headers["cache-control"] == "no-store"
        assert sql_count == 0
    finally:
        event.remove(db_engine, "before_cursor_execute", count_queries)


def test_redirect_caps_redis_ttl_to_expiration_and_skips_subsecond_cache(
    client: TestClient,
    db_session: Session,
    clean_redis: Redis,
) -> None:
    """T-9 / FR-5 AC-5.1: TTL <= remaining seconds; < 1s remaining returns 302 without caching."""
    soon_resp = client.post(
        "/api/links",
        json={
            "target_url": "https://example.com/short-ttl",
            "expires_at": (datetime.now(UTC) + timedelta(seconds=30)).isoformat(),
        },
    )
    assert soon_resp.status_code == 201
    soon_code = soon_resp.json()["code"]

    r1 = client.get(f"/{soon_code}", follow_redirects=False)
    assert r1.status_code == 302
    ttl = clean_redis.ttl(f"link:{soon_code}")
    assert 0 < ttl <= 30

    subsecond_link = Link(
        code="subsec",
        target_url="https://example.com/subsecond",
        expires_at=datetime.now(UTC) + timedelta(milliseconds=900),
    )
    db_session.add(subsecond_link)
    db_session.commit()

    r2 = client.get("/subsec", follow_redirects=False)
    assert r2.status_code == 302
    assert r2.headers["location"] == "https://example.com/subsecond"
    assert clean_redis.get("link:subsec") is None


def test_expired_cached_entry_returns_410_and_evicts_stale_key(
    client: TestClient,
    clean_redis: Redis,
) -> None:
    """T-9 / FR-4 AC-4.4: Expired cached payload returns 410 and deletes stale Redis key."""
    stale_payload = json.dumps(
        {
            "target_url": "https://example.com/stale",
            "expires_at": (datetime.now(UTC) - timedelta(seconds=5))
            .isoformat()
            .replace("+00:00", "Z"),
        }
    )
    clean_redis.set("link:stale1", stale_payload, ex=60)

    resp = client.get("/stale1", follow_redirects=False)

    assert resp.status_code == 410
    assert resp.json()["error"]["code"] == "LINK_EXPIRED"
    assert "location" not in resp.headers
    assert clean_redis.get("link:stale1") is None


def test_redirect_falls_back_to_postgres_and_logs_warning_when_redis_down(
    client: TestClient,
    app_with_state: FastAPI,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """T-9 / FR-5 AC-5.5, NFR-4: Redis failure logs warning and still redirects via Postgres."""
    create_resp = client.post(
        "/api/links",
        json={"target_url": "https://example.com/fallback-ok"},
    )
    assert create_resp.status_code == 201
    code = create_resp.json()["code"]

    app_with_state.state.redis_client = _FailingRedisClient()
    with caplog.at_level(logging.WARNING):
        resp = client.get(f"/{code}", follow_redirects=False)

    assert resp.status_code == 302
    assert resp.headers["location"] == "https://example.com/fallback-ok"
    assert "redis_cache_unavailable" in caplog.text


def test_corrupt_cached_payload_evicts_and_falls_back_to_postgres(
    client: TestClient,
    clean_redis: Redis,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """T-9 / FR-5: Corrupt cache entry logs warning, evicts bad key, and serves from Postgres."""
    create_resp = client.post(
        "/api/links",
        json={"target_url": "https://example.com/recovered"},
    )
    assert create_resp.status_code == 201
    code = create_resp.json()["code"]

    clean_redis.set(f"link:{code}", "{not-valid-json", ex=60)
    with caplog.at_level(logging.WARNING):
        resp = client.get(f"/{code}", follow_redirects=False)

    assert resp.status_code == 302
    assert resp.headers["location"] == "https://example.com/recovered"
    assert "redis_cache_corrupt" in caplog.text
    cached = clean_redis.get(f"link:{code}")
    assert cached is not None
    assert json.loads(cached)["target_url"] == "https://example.com/recovered"
