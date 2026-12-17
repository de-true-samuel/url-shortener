"""HTTP routes for link management (/api/links)."""

from typing import Annotated

from fastapi import APIRouter, Depends, status
from redis import Redis
from sqlalchemy.orm import Session

from url_shortener.api.dependencies import (
    enforce_authenticated_rate_limit,
    enforce_create_link_rate_limit,
    get_app_settings,
)
from url_shortener.core.config import Settings
from url_shortener.db.models import ApiKey
from url_shortener.db.redis import get_redis
from url_shortener.db.session import get_db
from url_shortener.schemas.error import ErrorResponse
from url_shortener.schemas.link import CreateLinkRequest, LinkResponse
from url_shortener.services.links import create_link, delete_link, get_link

router = APIRouter(prefix="/api/links", tags=["Links"])


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=LinkResponse,
    responses={
        status.HTTP_401_UNAUTHORIZED: {"model": ErrorResponse},
        status.HTTP_409_CONFLICT: {"model": ErrorResponse},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": ErrorResponse},
        status.HTTP_429_TOO_MANY_REQUESTS: {"model": ErrorResponse},
    },
)
def create_short_link(
    payload: CreateLinkRequest,
    api_key: Annotated[ApiKey | None, Depends(enforce_create_link_rate_limit)],
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_app_settings)],
) -> LinkResponse:
    """Create a shortened link from a target URL."""
    return create_link(
        db,
        target_url=payload.target_url,
        base_url=settings.base_url,
        custom_alias=payload.custom_alias,
        expires_at=payload.expires_at,
        max_url_length=settings.max_url_length,
        block_private_ips=settings.block_private_ips,
        api_key_id=api_key.id if api_key is not None else None,
    )


@router.get(
    "/{code}",
    status_code=status.HTTP_200_OK,
    response_model=LinkResponse,
    responses={
        status.HTTP_401_UNAUTHORIZED: {"model": ErrorResponse},
        status.HTTP_403_FORBIDDEN: {"model": ErrorResponse},
        status.HTTP_404_NOT_FOUND: {"model": ErrorResponse},
        status.HTTP_429_TOO_MANY_REQUESTS: {"model": ErrorResponse},
    },
)
def inspect_short_link(
    code: str,
    api_key: Annotated[ApiKey, Depends(enforce_authenticated_rate_limit)],
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_app_settings)],
) -> LinkResponse:
    """Inspect metadata for an API-key owner's short link."""
    return get_link(
        db,
        code,
        base_url=settings.base_url,
        api_key_id=api_key.id,
    )


@router.delete(
    "/{code}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        status.HTTP_401_UNAUTHORIZED: {"model": ErrorResponse},
        status.HTTP_403_FORBIDDEN: {"model": ErrorResponse},
        status.HTTP_404_NOT_FOUND: {"model": ErrorResponse},
        status.HTTP_429_TOO_MANY_REQUESTS: {"model": ErrorResponse},
    },
)
def delete_short_link(
    code: str,
    api_key: Annotated[ApiKey, Depends(enforce_authenticated_rate_limit)],
    db: Annotated[Session, Depends(get_db)],
    redis_client: Annotated[Redis | None, Depends(get_redis)],
) -> None:
    """Delete an API-key owner's short link and evict its cached redirect."""
    delete_link(
        db,
        code,
        api_key_id=api_key.id,
        redis_client=redis_client,
    )
