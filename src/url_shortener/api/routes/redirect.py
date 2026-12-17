"""HTTP route for short-link redirects (GET /{code})."""

from typing import Annotated

from fastapi import APIRouter, Depends, status
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from url_shortener.db.session import get_db
from url_shortener.services.links import resolve_link

router = APIRouter(tags=["Redirect"])


@router.get("/{code}", status_code=status.HTTP_302_FOUND)
def redirect_to_target(
    code: str,
    db: Annotated[Session, Depends(get_db)],
) -> RedirectResponse:
    """Resolve a short code and issue a non-cached 302 redirect."""
    target_url = resolve_link(db, code)
    return RedirectResponse(
        url=target_url,
        status_code=status.HTTP_302_FOUND,
        headers={"Cache-Control": "no-store"},
    )
