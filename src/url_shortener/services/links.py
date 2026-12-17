"""Link creation and redirect resolution business logic (T-5, FR-1, FR-5)."""

from datetime import UTC, datetime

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


def resolve_link(db: Session, code: str) -> str:
    """Resolve an active, non-expired short code to its target_url."""
    link = db.execute(select(Link).where(Link.code == code)).scalar_one_or_none()
    if link is None:
        raise AppError(
            status_code=404,
            code="LINK_NOT_FOUND",
            message=f"Short link '{code}' was not found.",
        )
    if link.expires_at is not None and _to_utc(link.expires_at) <= datetime.now(UTC):
        raise AppError(
            status_code=410,
            code="LINK_EXPIRED",
            message=f"Short link '{code}' has expired.",
        )
    return link.target_url
