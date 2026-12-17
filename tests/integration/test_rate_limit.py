"""Integration tests for atomic Redis sliding-window rate limiting (T-10, FR-8)."""

import logging
import time
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from redis import Redis
from redis.exceptions import ConnectionError as RedisConnectionError
from sqlalchemy import Engine

from url_shortener.core.config import Settings
from url_shortener.main import create_app


class _FailingRateLimitRedisClient:
    """Test double simulating a Redis outage during rate-limit script evaluation."""

    def eval(self, *_args: object, **_kwargs: object) -> object:
        raise RedisConnectionError("Simulated Redis outage during rate limit check")

    def close(self) -> None:
        return None


def _build_rate_limit_app(
    test_settings: Settings,
    *,
    limit: int,
    window_seconds: int = 60,
    trust_proxy_headers: bool = False,
    trusted_proxy_hops: int = 1,
) -> FastAPI:
    app_settings = test_settings.model_copy(
        update={
            "app_env": "test",
            "database_url": test_settings.test_database_url,
            "redis_url": test_settings.test_redis_url,
            "rate_limit_anon_per_window": limit,
            "rate_limit_window_seconds": window_seconds,
            "trust_proxy_headers": trust_proxy_headers,
            "trusted_proxy_hops": trusted_proxy_hops,
        }
    )
    return create_app(app_settings)


def test_rate_limit_enforces_quota_headers_and_does_not_add_zset_on_429(
    clean_db: Engine,
    clean_redis: Redis,
    test_settings: Settings,
) -> None:
    """T-10 / FR-8 AC-8.1: Limit=2 allows 2, rejects 3rd with 429 + Retry-After, ZCARD stays 2."""
    app = _build_rate_limit_app(test_settings, limit=2, window_seconds=60)
    with TestClient(app) as client:
        r1 = client.post("/api/links", json={"target_url": "https://example.com/1"})
        assert r1.status_code == 201
        assert r1.headers["X-RateLimit-Limit"] == "2"
        assert r1.headers["X-RateLimit-Remaining"] == "1"
        assert int(r1.headers["X-RateLimit-Reset"]) >= int(time.time())
        assert "Retry-After" not in r1.headers

        r2 = client.post("/api/links", json={"target_url": "https://example.com/2"})
        assert r2.status_code == 201
        assert r2.headers["X-RateLimit-Limit"] == "2"
        assert r2.headers["X-RateLimit-Remaining"] == "0"
        assert int(r2.headers["X-RateLimit-Reset"]) >= int(time.time())
        assert "Retry-After" not in r2.headers

        r3 = client.post("/api/links", json={"target_url": "https://example.com/3"})
        assert r3.status_code == 429
        assert r3.json()["error"]["code"] == "RATE_LIMIT_EXCEEDED"
        assert r3.headers["X-RateLimit-Limit"] == "2"
        assert r3.headers["X-RateLimit-Remaining"] == "0"
        assert int(r3.headers["X-RateLimit-Reset"]) >= int(time.time())
        assert int(r3.headers["Retry-After"]) >= 1

    assert clean_redis.zcard("rl:ip:testclient") == 2


def test_rate_limit_isolates_ips_and_resists_leftmost_xff_spoofing(
    clean_db: Engine,
    clean_redis: Redis,
    test_settings: Settings,
) -> None:
    """T-10 / FR-8: Distinct right-hand IPs have isolated quotas; leftmost spoof cannot bypass."""
    app = _build_rate_limit_app(
        test_settings,
        limit=1,
        window_seconds=60,
        trust_proxy_headers=True,
        trusted_proxy_hops=1,
    )
    with TestClient(app) as client:
        first_caller = client.post(
            "/api/links",
            headers={"X-Forwarded-For": "198.51.100.1, 203.0.113.10"},
            json={"target_url": "https://example.com/a"},
        )
        assert first_caller.status_code == 201

        spoofed_same_caller = client.post(
            "/api/links",
            headers={"X-Forwarded-For": "192.0.2.99, 203.0.113.10"},
            json={"target_url": "https://example.com/b"},
        )
        assert spoofed_same_caller.status_code == 429

        second_caller = client.post(
            "/api/links",
            headers={"X-Forwarded-For": "203.0.113.20"},
            json={"target_url": "https://example.com/c"},
        )
        assert second_caller.status_code == 201


def test_rate_limit_recovers_after_window_elapses(
    clean_db: Engine,
    clean_redis: Redis,
    test_settings: Settings,
) -> None:
    """T-10 / FR-8 AC-8.3: Requests succeed again once the sliding window expires."""
    app = _build_rate_limit_app(test_settings, limit=1, window_seconds=1)
    with TestClient(app) as client:
        first = client.post("/api/links", json={"target_url": "https://example.com/w1"})
        assert first.status_code == 201
        blocked = client.post("/api/links", json={"target_url": "https://example.com/w2"})
        assert blocked.status_code == 429
        time.sleep(1.1)
        recovered = client.post("/api/links", json={"target_url": "https://example.com/w3"})
        assert recovered.status_code == 201
        assert recovered.headers["X-RateLimit-Remaining"] == "0"


def test_rate_limit_concurrent_burst_is_atomic(
    clean_db: Engine,
    clean_redis: Redis,
    test_settings: Settings,
) -> None:
    """T-10 / FR-8: Atomic Lua ZSET script enforces exact quota under concurrent bursts."""
    app = _build_rate_limit_app(test_settings, limit=3, window_seconds=60)
    with TestClient(app) as client:

        def _post(idx: int) -> int:
            resp = client.post(
                "/api/links",
                json={"target_url": f"https://example.com/burst/{idx}"},
            )
            return resp.status_code

        with ThreadPoolExecutor(max_workers=8) as pool:
            statuses = list(pool.map(_post, range(8)))

    assert statuses.count(201) == 3
    assert statuses.count(429) == 5


def test_rate_limit_fails_open_and_logs_warning_when_redis_unavailable(
    clean_db: Engine,
    clean_redis: Redis,
    test_settings: Settings,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """T-10 / FR-8 AC-8.4: Redis failure fails open cleanly and logs warning."""
    app = _build_rate_limit_app(test_settings, limit=2, window_seconds=60)
    with TestClient(app) as client:
        app.state.redis_client = _FailingRateLimitRedisClient()
        with caplog.at_level(logging.WARNING):
            resp = client.post("/api/links", json={"target_url": "https://example.com/outage-ok"})

    assert resp.status_code == 201
    assert "redis_rate_limit_unavailable" in caplog.text


def test_rate_limit_preserves_headers_on_422_and_fails_open_when_client_none(
    clean_db: Engine,
    clean_redis: Redis,
    test_settings: Settings,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """T-10 / FR-8: Downstream 422 retains rate headers; None Redis client fails open."""
    app = _build_rate_limit_app(test_settings, limit=2, window_seconds=60)
    with TestClient(app) as client:
        bad_resp = client.post("/api/links", json={"target_url": "ftp://example.com/bad"})
        assert bad_resp.status_code == 422
        assert bad_resp.json()["error"]["code"] == "INVALID_URL_SCHEME"
        assert bad_resp.headers["X-RateLimit-Limit"] == "2"
        assert bad_resp.headers["X-RateLimit-Remaining"] == "1"
        assert int(bad_resp.headers["X-RateLimit-Reset"]) >= int(time.time())

        app.state.redis_client = None
        with caplog.at_level(logging.WARNING):
            no_client_resp = client.post(
                "/api/links", json={"target_url": "https://example.com/ok"}
            )
        assert no_client_resp.status_code == 201
        assert "redis_rate_limit_unavailable" in caplog.text
