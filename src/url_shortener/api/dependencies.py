"""Shared FastAPI dependencies for configuration and request guards."""

from typing import cast

from fastapi import Request

from url_shortener.core.config import Settings


def get_app_settings(request: Request) -> Settings:
    """Return the active Settings attached to FastAPI application state."""
    return cast(Settings, request.app.state.settings)
