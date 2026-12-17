"""Unit tests for Redis redirect cache TTL calculation and client config (T-9, FR-5)."""

from datetime import UTC, datetime, timedelta

from redis import Redis

from url_shortener.db.redis import create_redis_client
from url_shortener.services.links import compute_cache_ttl_seconds


def test_ttl_without_expiration_uses_default() -> None:
    now = datetime(2026, 12, 17, 12, 0, 0, tzinfo=UTC)
    assert compute_cache_ttl_seconds(None, default_ttl_seconds=3600, now_utc=now) == 3600


def test_ttl_caps_at_default_when_expiration_is_further() -> None:
    now = datetime(2026, 12, 17, 12, 0, 0, tzinfo=UTC)
    expires_at = now + timedelta(hours=4)
    assert compute_cache_ttl_seconds(expires_at, default_ttl_seconds=3600, now_utc=now) == 3600


def test_ttl_caps_at_remaining_whole_seconds_when_expiring_sooner() -> None:
    now = datetime(2026, 12, 17, 12, 0, 0, tzinfo=UTC)
    expires_at = now + timedelta(seconds=125, milliseconds=900)
    assert compute_cache_ttl_seconds(expires_at, default_ttl_seconds=3600, now_utc=now) == 125


def test_ttl_returns_none_for_subsecond_remaining_without_error() -> None:
    now = datetime(2026, 12, 17, 12, 0, 0, tzinfo=UTC)
    expires_at = now + timedelta(milliseconds=500)
    assert compute_cache_ttl_seconds(expires_at, default_ttl_seconds=3600, now_utc=now) is None


def test_ttl_returns_none_when_already_expired_or_non_positive_default() -> None:
    now = datetime(2026, 12, 17, 12, 0, 0, tzinfo=UTC)
    assert compute_cache_ttl_seconds(now, default_ttl_seconds=3600, now_utc=now) is None
    assert (
        compute_cache_ttl_seconds(now - timedelta(seconds=1), default_ttl_seconds=3600, now_utc=now)
        is None
    )
    assert compute_cache_ttl_seconds(None, default_ttl_seconds=0, now_utc=now) is None


def test_create_redis_client_supports_plain_and_tls_schemes() -> None:
    plain_client = create_redis_client("redis://localhost:6379/1")
    tls_client = create_redis_client("rediss://default:secret@example.com:6379/0")
    try:
        assert isinstance(plain_client, Redis)
        assert isinstance(tls_client, Redis)
    finally:
        plain_client.close()
        tls_client.close()
