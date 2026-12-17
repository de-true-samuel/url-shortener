"""Pydantic schemas for link creation and metadata responses."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class CreateLinkRequest(BaseModel):
    """Request payload for POST /api/links."""

    model_config = ConfigDict(extra="forbid")

    target_url: str
    custom_alias: str | None = None
    expires_at: datetime | None = None


class LinkResponse(BaseModel):
    """Response payload for created or inspected links."""

    code: str
    short_url: str
    target_url: str
    created_at: datetime
    expires_at: datetime | None = None
    is_expired: bool = False
