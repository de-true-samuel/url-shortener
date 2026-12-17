"""Redis client factory, FastAPI dependency, and health probe helpers (T-9)."""

from typing import cast

from fastapi import Request
from redis import Redis
from redis.exceptions import RedisError

from url_shortener.core.logging import get_logger

logger = get_logger("url_shortener.db.redis")


def create_redis_client(
    redis_url: str,
    *,
    socket_connect_timeout: float = 0.5,
    socket_timeout: float = 0.5,
) -> Redis:
    """Create a synchronous Redis client supporting redis:// and rediss:// without startup I/O."""
    return Redis.from_url(
        redis_url,
        decode_responses=True,
        socket_connect_timeout=socket_connect_timeout,
        socket_timeout=socket_timeout,
    )


def get_redis(request: Request) -> Redis | None:
    """FastAPI dependency returning the app-scoped Redis client, if configured."""
    return cast(Redis | None, getattr(request.app.state, "redis_client", None))


def ping_redis(client: Redis | None) -> bool:
    """Return True if Redis responds to PING, otherwise log and return False."""
    if client is None:
        return False
    try:
        return bool(client.ping())
    except RedisError as exc:
        logger.warning("redis_ping_failed err=%s", exc)
        return False
