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
from url_shortener.services.short_code import encode_base62, is_reserved_code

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


def create_link(
    db: Session,
    *,
    target_url: str,
    base_url: str,
    max_url_length: int = 2048,
    block_private_ips: bool = True,
    api_key_id: int | None = None,
) -> LinkResponse:
    """Create a short link using atomic sequence allocation and Base62 encoding."""
    cleaned_url = validate_target_url(
        target_url,
        base_url=base_url,
        max_url_length=max_url_length,
        block_private_ips=block_private_ips,
    )

    for _ in range(MAX_CODE_GENERATION_ATTEMPTS):
        link_id = int(
            db.execute(text("SELECT nextval(pg_get_serial_sequence('links', 'id'))")).scalar_one()
        )
        code = encode_base62(link_id)
        if is_reserved_code(code):
            continue

        link = Link(
            id=link_id,
            code=code,
            target_url=cleaned_url,
            api_key_id=api_key_id,
        )
        try:
            with db.begin_nested():
                db.add(link)
                db.flush()
        except IntegrityError:
            # A prior custom alias already claimed this Base62 code; draw next sequence ID.
            continue

        db.commit()
        db.refresh(link)
        return _to_link_response(link, base_url)

    logger.error("Exhausted %d attempts generating unique short code", MAX_CODE_GENERATION_ATTEMPTS)
    raise AppError(
        status_code=500,
        code="INTERNAL_ERROR",
        message="Unable to generate a unique short code.",
    )


def resolve_link(db: Session, code: str) -> str:
    """Resolve an active short code to its target_url."""
    link = db.execute(select(Link).where(Link.code == code)).scalar_one_or_none()
    if link is None:
        raise AppError(
            status_code=404,
            code="LINK_NOT_FOUND",
            message=f"Short link '{code}' was not found.",
        )
    return link.target_url
