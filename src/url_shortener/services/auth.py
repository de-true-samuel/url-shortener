"""API-key provisioning, revocation, and authentication services (T-11, FR-7, NFR-3)."""

import hmac
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from url_shortener.core.errors import AppError
from url_shortener.core.security import generate_api_key, hash_api_key
from url_shortener.db.models import ApiKey


class ApiKeyNotFoundError(LookupError):
    """Raised when a target API key cannot be located for revocation."""


class AmbiguousApiKeyError(LookupError):
    """Raised when revoking by --name matches multiple API keys."""

    def __init__(self, name: str, matching_ids: list[int]) -> None:
        self.name = name
        self.matching_ids = matching_ids
        ids_display = ", ".join(str(kid) for kid in matching_ids)
        super().__init__(
            f"Multiple API keys share name {name!r} (matching IDs: {ids_display}). "
            "Re-run with --id."
        )


def create_api_key(db: Session, *, name: str, pepper: str = "") -> tuple[ApiKey, str]:
    """Create a hashed API key record and return (ApiKey, raw_key) once."""
    cleaned_name = name.strip()
    if not cleaned_name or len(cleaned_name) > 100:
        raise ValueError("API key name must be between 1 and 100 characters.")

    raw_key = generate_api_key()
    key_hash = hash_api_key(raw_key, pepper=pepper)
    api_key = ApiKey(name=cleaned_name, key_hash=key_hash)
    db.add(api_key)
    db.commit()
    db.refresh(api_key)
    return api_key, raw_key


def revoke_api_key(
    db: Session,
    *,
    key_id: int | None = None,
    name: str | None = None,
) -> ApiKey:
    """Revoke an API key by unique ID or unambiguous name."""
    target: ApiKey | None = None
    if key_id is not None:
        target = db.get(ApiKey, key_id)
        if target is None:
            raise ApiKeyNotFoundError(f"No API key found with id={key_id}.")
    elif name is not None:
        cleaned_name = name.strip()
        matches = list(
            db.execute(select(ApiKey).where(ApiKey.name == cleaned_name).order_by(ApiKey.id))
            .scalars()
            .all()
        )
        if not matches:
            raise ApiKeyNotFoundError(f"No API key found with name={cleaned_name!r}.")
        if len(matches) > 1:
            raise AmbiguousApiKeyError(cleaned_name, [item.id for item in matches])
        target = matches[0]
    else:
        raise ValueError("Either key_id or name must be provided.")

    if target.revoked_at is None:
        target.revoked_at = datetime.now(UTC)
        db.commit()
        db.refresh(target)
    return target


def authenticate_api_key(db: Session, raw_key: str, *, pepper: str = "") -> ApiKey:
    """Verify a raw X-API-Key token against indexed hashes without logging plaintext keys."""
    if not raw_key.strip():
        raise AppError(
            status_code=401,
            code="UNAUTHORIZED",
            message="Invalid or revoked API key.",
        )

    candidate_hash = hash_api_key(raw_key, pepper=pepper)
    api_key = db.execute(
        select(ApiKey).where(ApiKey.key_hash == candidate_hash)
    ).scalar_one_or_none()
    if (
        api_key is None
        or not hmac.compare_digest(api_key.key_hash, candidate_hash)
        or api_key.revoked_at is not None
    ):
        raise AppError(
            status_code=401,
            code="UNAUTHORIZED",
            message="Invalid or revoked API key.",
        )
    return api_key
