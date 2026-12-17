"""Link creation and redirect resolution business logic (T-5, T-7, T-8, T-9)."""

import json
from datetime import UTC, datetime

from redis import Redis
from redis.exceptions import RedisError
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from url_shortener.core.errors import AppError
from url_shortener.core.logging import get_logger
from url_shortener.core.security import validate_target_url
from url_shortener.db.models import Link
from url_shortener.schemas.link import LinkResponse
from url_shortener.services.short_code import (
    encode_base62,
    is_reserved_code,
    validate_custom_alias,
)

logger = get_logger("url_shortener.services.links")

MAX_CODE_GENERATION_ATTEMPTS = 5


def _to_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def _to_link_response(link: Link, base_url: str) -> LinkResponse:
    now_utc = datetime.now(UTC)
    expires_at = _to_utc(link.expires_at) if link.expires_at is not None else None
    is_expired = expires_at is not None and expires_at <= now_utc
    return LinkResponse(
        code=link.code,
        short_url=f"{base_url.rstrip('/')}/{link.code}",
        target_url=link.target_url,
        created_at=_to_utc(link.created_at),
        expires_at=expires_at,
        is_expired=is_expired,
    )


def _next_link_id(db: Session) -> int:
    return int(
        db.execute(text("SELECT nextval(pg_get_serial_sequence('links', 'id'))")).scalar_one()
    )


def _validate_expires_at(expires_at: datetime | None) -> datetime | None:
    if expires_at is None:
        return None
    if expires_at.tzinfo is None or expires_at.utcoffset() is None:
        raise AppError(
            status_code=422,
            code="INVALID_EXPIRATION",
            message="Expiration timestamp must include a timezone offset or 'Z'.",
        )
    utc_expires = expires_at.astimezone(UTC)
    if utc_expires <= datetime.now(UTC):
        raise AppError(
            status_code=422,
            code="INVALID_EXPIRATION",
            message="Expiration timestamp must be in the future.",
        )
    return utc_expires


def _try_insert_link(
    db: Session,
    *,
    link_id: int,
    code: str,
    target_url: str,
    expires_at: datetime | None,
    api_key_id: int | None,
) -> Link | None:
    """Attempt a savepoint-guarded insert; return None on IntegrityError."""
    link = Link(
        id=link_id,
        code=code,
        target_url=target_url,
        expires_at=expires_at,
        api_key_id=api_key_id,
    )
    try:
        with db.begin_nested():
            db.add(link)
            db.flush()
    except IntegrityError:
        return None

    db.commit()
    db.refresh(link)
    return link


def create_link(
    db: Session,
    *,
    target_url: str,
    base_url: str,
    custom_alias: str | None = None,
    expires_at: datetime | None = None,
    max_url_length: int = 2048,
    block_private_ips: bool = True,
    api_key_id: int | None = None,
) -> LinkResponse:
    """Create a short link via custom alias or atomic Base62 sequence allocation."""
    cleaned_url = validate_target_url(
        target_url,
        base_url=base_url,
        max_url_length=max_url_length,
        block_private_ips=block_private_ips,
    )
    validated_expires_at = _validate_expires_at(expires_at)

    if custom_alias is not None:
        validated_alias = validate_custom_alias(custom_alias)
        inserted = _try_insert_link(
            db,
            link_id=_next_link_id(db),
            code=validated_alias,
            target_url=cleaned_url,
            expires_at=validated_expires_at,
            api_key_id=api_key_id,
        )
        if inserted is None:
            db.rollback()
            raise AppError(
                status_code=409,
                code="ALIAS_ALREADY_TAKEN",
                message=f"Custom alias '{validated_alias}' is already taken.",
            )
        return _to_link_response(inserted, base_url)

    for _ in range(MAX_CODE_GENERATION_ATTEMPTS):
        link_id = _next_link_id(db)
        code = encode_base62(link_id)
        if is_reserved_code(code):
            continue

        inserted = _try_insert_link(
            db,
            link_id=link_id,
            code=code,
            target_url=cleaned_url,
            expires_at=validated_expires_at,
            api_key_id=api_key_id,
        )
        if inserted is not None:
            return _to_link_response(inserted, base_url)

    logger.error("Exhausted %d attempts generating unique short code", MAX_CODE_GENERATION_ATTEMPTS)
    raise AppError(
        status_code=500,
        code="INTERNAL_ERROR",
        message="Unable to generate a unique short code.",
    )


def link_cache_key(code: str) -> str:
    """Return the Redis key used to cache redirect targets for a short code."""
    return f"link:{code}"


def compute_cache_ttl_seconds(
    expires_at: datetime | None,
    *,
    default_ttl_seconds: int = 3600,
    now_utc: datetime | None = None,
) -> int | None:
    """Compute cache TTL capped by expires_at, returning None when < 1s remains or uncacheable."""
    if default_ttl_seconds <= 0:
        return None
    if expires_at is None:
        return default_ttl_seconds
    current_utc = _to_utc(now_utc) if now_utc is not None else datetime.now(UTC)
    remaining = (_to_utc(expires_at) - current_utc).total_seconds()
    if remaining < 1.0:
        return None
    return min(default_ttl_seconds, int(remaining))


def _delete_cached_link(redis_client: Redis, code: str) -> None:
    """Best-effort eviction of a cached redirect key."""
    try:
        redis_client.delete(link_cache_key(code))
    except RedisError as exc:
        logger.warning("redis_cache_unavailable op=delete code=%s err=%s", code, exc)


def _read_cached_link(redis_client: Redis, code: str) -> str | None:
    """Read target_url from Redis cache, enforcing expires_at defense-in-depth."""
    cache_key = link_cache_key(code)
    try:
        raw_payload = redis_client.get(cache_key)
    except RedisError as exc:
        logger.warning("redis_cache_unavailable op=get code=%s err=%s", code, exc)
        return None

    if raw_payload is None:
        return None

    try:
        payload = json.loads(raw_payload)
        target_url = payload["target_url"]
        expires_raw = payload.get("expires_at")
        if not isinstance(target_url, str):
            raise TypeError("Cached target_url is not a string")
        expires_at = (
            _to_utc(datetime.fromisoformat(expires_raw)) if isinstance(expires_raw, str) else None
        )
    except (ValueError, KeyError, TypeError) as exc:
        logger.warning("redis_cache_corrupt code=%s err=%s", code, exc)
        _delete_cached_link(redis_client, code)
        return None

    if expires_at is not None and expires_at <= datetime.now(UTC):
        _delete_cached_link(redis_client, code)
        raise AppError(
            status_code=410,
            code="LINK_EXPIRED",
            message=f"Short link '{code}' has expired.",
        )

    return target_url


def _write_cached_link(
    redis_client: Redis,
    code: str,
    target_url: str,
    expires_at: datetime | None,
    *,
    default_ttl_seconds: int,
) -> None:
    """Best-effort write of redirect payload to Redis with expiration-safe TTL."""
    ttl = compute_cache_ttl_seconds(
        expires_at,
        default_ttl_seconds=default_ttl_seconds,
    )
    if ttl is None:
        return

    payload = json.dumps(
        {
            "target_url": target_url,
            "expires_at": (
                _to_utc(expires_at).isoformat().replace("+00:00", "Z")
                if expires_at is not None
                else None
            ),
        }
    )
    try:
        redis_client.set(link_cache_key(code), payload, ex=ttl)
    except RedisError as exc:
        logger.warning("redis_cache_unavailable op=set code=%s err=%s", code, exc)


def resolve_link(
    db: Session,
    code: str,
    *,
    redis_client: Redis | None = None,
    cache_ttl_seconds: int = 3600,
) -> str:
    """Resolve an active, non-expired short code via Redis cache-aside with Postgres fallback."""
    if redis_client is not None:
        cached_target = _read_cached_link(redis_client, code)
        if cached_target is not None:
            return cached_target

    link = db.execute(select(Link).where(Link.code == code)).scalar_one_or_none()
    if link is None:
        raise AppError(
            status_code=404,
            code="LINK_NOT_FOUND",
            message=f"Short link '{code}' was not found.",
        )

    expires_at = _to_utc(link.expires_at) if link.expires_at is not None else None
    if expires_at is not None and expires_at <= datetime.now(UTC):
        if redis_client is not None:
            _delete_cached_link(redis_client, code)
        raise AppError(
            status_code=410,
            code="LINK_EXPIRED",
            message=f"Short link '{code}' has expired.",
        )

    if redis_client is not None:
        _write_cached_link(
            redis_client,
            code,
            link.target_url,
            expires_at,
            default_ttl_seconds=cache_ttl_seconds,
        )

    return link.target_url


def _get_owned_link(db: Session, code: str, *, api_key_id: int) -> Link:
    """Fetch a link by exact code and enforce API-key ownership."""
    link = db.execute(select(Link).where(Link.code == code)).scalar_one_or_none()
    if link is None:
        raise AppError(
            status_code=404,
            code="LINK_NOT_FOUND",
            message=f"Short link '{code}' was not found.",
        )
    if link.api_key_id is None or link.api_key_id != api_key_id:
        raise AppError(
            status_code=403,
            code="FORBIDDEN",
            message="You do not have permission to access this link.",
        )
    return link


def get_link(
    db: Session,
    code: str,
    *,
    base_url: str,
    api_key_id: int,
) -> LinkResponse:
    """Return link metadata for its owner (including expired links with is_expired=True)."""
    link = _get_owned_link(db, code, api_key_id=api_key_id)
    return _to_link_response(link, base_url)


def delete_link(
    db: Session,
    code: str,
    *,
    api_key_id: int,
    redis_client: Redis | None = None,
) -> None:
    """Delete an owner's link from Postgres and evict its Redis cache key best-effort."""
    link = _get_owned_link(db, code, api_key_id=api_key_id)
    db.delete(link)
    db.commit()
    if redis_client is not None:
        _delete_cached_link(redis_client, code)
