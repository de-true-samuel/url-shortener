"""FastAPI application factory and module entrypoint."""

from fastapi import FastAPI

from url_shortener.core.config import Settings, get_settings
from url_shortener.core.errors import register_exception_handlers
from url_shortener.core.logging import configure_logging


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure the FastAPI app without performing I/O at import time."""
    active_settings = settings or get_settings()
    configure_logging(active_settings.log_level)

    application = FastAPI(
        title="URL Shortener",
        version="0.1.0",
        description="Production-style URL shortener built with FastAPI, PostgreSQL, and Redis.",
    )
    register_exception_handlers(application)

    @application.get("/health", tags=["Health"])
    def health_check() -> dict[str, str]:
        return {"status": "ok"}

    return application


app = create_app()
