"""Atomic Redis sliding-window rate limiting service (T-10, FR-8, ADR-005)."""

import math
import time
from typing import cast
from uuid import uuid4

from redis import Redis
from redis.exceptions import RedisError

from url_shortener.core.errors import AppError
from url_shortener.core.logging import get_logger

logger = get_logger("url_shortener.services.rate_limit")

SLIDING_WINDOW_LUA = """
local key = KEYS[1]
local now_ms = tonumber(ARGV[1])
local window_ms = tonumber(ARGV[2])
local limit = tonumber(ARGV[3])
local member = ARGV[4]

local cutoff_ms = now_ms - window_ms
redis.call("ZREMRANGEBYSCORE", key, "-inf", cutoff_ms)

local count = tonumber(redis.call("ZCARD", key))
local oldest = redis.call("ZRANGE", key, 0, 0, "WITHSCORES")

if count >= limit then
    local oldest_ms = now_ms
    if #oldest >= 2 then
        oldest_ms = tonumber(oldest[2])
    end
    local reset_ms = oldest_ms + window_ms
    local wait_ms = math.max(1, reset_ms - now_ms)
    return {0, 0, reset_ms, wait_ms}
end

redis.call("ZADD", key, now_ms, member)
redis.call("PEXPIRE", key, window_ms)

local first_ms = now_ms
if count > 0 and #oldest >= 2 then
    first_ms = tonumber(oldest[2])
end
local reset_ms = first_ms + window_ms
local remaining = math.max(0, limit - (count + 1))
return {1, remaining, reset_ms, 0}
"""


def rate_limit_key(scope: str, identifier: str) -> str:
    """Build the Redis sorted-set key for a rate-limit bucket."""
    return f"rl:{scope}:{identifier}"


def enforce_rate_limit(
    redis_client: Redis | None,
    *,
    scope: str,
    identifier: str,
    limit: int,
    window_seconds: int,
) -> dict[str, str]:
    """Enforce an atomic Redis ZSET sliding-window quota and return X-RateLimit headers."""
    if redis_client is None:
        logger.warning(
            "redis_rate_limit_unavailable scope=%s identifier=%s err=no_client",
            scope,
            identifier,
        )
        return {}

    now_ms = int(time.time() * 1000)
    window_ms = max(1, window_seconds) * 1000
    member = f"{now_ms}:{uuid4().hex}"
    key = rate_limit_key(scope, identifier)

    try:
        raw_result = cast(
            list[int | float | str],
            redis_client.eval(SLIDING_WINDOW_LUA, 1, key, now_ms, window_ms, limit, member),
        )
    except RedisError as exc:
        logger.warning(
            "redis_rate_limit_unavailable scope=%s identifier=%s err=%s",
            scope,
            identifier,
            exc,
        )
        return {}

    allowed = int(raw_result[0]) == 1
    remaining = int(raw_result[1])
    reset_epoch = math.ceil(float(raw_result[2]) / 1000)

    headers = {
        "X-RateLimit-Limit": str(limit),
        "X-RateLimit-Remaining": str(remaining),
        "X-RateLimit-Reset": str(reset_epoch),
    }

    if not allowed:
        retry_after = max(1, math.ceil(float(raw_result[3]) / 1000))
        headers["Retry-After"] = str(retry_after)
        raise AppError(
            status_code=429,
            code="RATE_LIMIT_EXCEEDED",
            message="Rate limit exceeded. Please retry later.",
            headers=headers,
        )

    return headers
