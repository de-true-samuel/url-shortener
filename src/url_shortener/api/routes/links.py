"""HTTP routes for link management (/api/links)."""

from typing import Annotated, cast

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from url_shortener.core.config import Settings
from url_shortener.db.session import get_db
from url_shortener.schemas.link import CreateLinkRequest, LinkResponse
from url_shortener.services.links import create_link

router = APIRouter(prefix="/api/links", tags=["Links"])


def _get_app_settings(request: Request) -> Settings:
    return cast(Settings, request.app.state.settings)


@router.post("", status_code=status.HTTP_201_CREATED, response_model=LinkResponse)
def create_short_link(
    payload: CreateLinkRequest,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(_get_app_settings)],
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
    )
