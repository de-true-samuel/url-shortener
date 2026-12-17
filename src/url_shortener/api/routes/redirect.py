"""HTTP route for short-link redirects (GET /{code})."""

from typing import Annotated

from fastapi import APIRouter, Depends, status
from fastapi.responses import RedirectResponse
from redis import Redis
from sqlalchemy.orm import Session

from url_shortener.api.dependencies import get_app_settings
from url_shortener.core.config import Settings
from url_shortener.db.redis import get_redis
from url_shortener.db.session import get_db
from url_shortener.schemas.error import ErrorResponse
from url_shortener.services.links import resolve_link

router = APIRouter(tags=["Redirect"])


@router.get(
    "/{code}",
    status_code=status.HTTP_302_FOUND,
    responses={
        status.HTTP_302_FOUND: {"description": "Redirect to target URL (Cache-Control: no-store)."},
        status.HTTP_404_NOT_FOUND: {"model": ErrorResponse},
        status.HTTP_410_GONE: {"model": ErrorResponse},
    },
)
def redirect_to_target(
    code: str,
    db: Annotated[Session, Depends(get_db)],
    redis_client: Annotated[Redis | None, Depends(get_redis)],
    settings: Annotated[Settings, Depends(get_app_settings)],
) -> RedirectResponse:
    """Resolve a short code and issue a non-cached 302 redirect."""
    target_url = resolve_link(
        db,
        code,
        redis_client=redis_client,
        cache_ttl_seconds=settings.cache_default_ttl_seconds,
    )
    return RedirectResponse(
        url=target_url,
        status_code=status.HTTP_302_FOUND,
        headers={"Cache-Control": "no-store"},
    )
