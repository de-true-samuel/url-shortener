"""FastAPI application factory and module entrypoint."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from url_shortener.core.config import Settings, get_settings
from url_shortener.core.errors import register_exception_handlers
from url_shortener.core.logging import configure_logging
from url_shortener.db.session import create_db_engine, create_session_factory


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure the FastAPI app without performing I/O at import time."""
    active_settings = settings or get_settings()
    configure_logging(active_settings.log_level)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        engine = create_db_engine(active_settings.database_url)
        app.state.settings = active_settings
        app.state.db_engine = engine
        app.state.session_factory = create_session_factory(engine)
        try:
            yield
        finally:
            engine.dispose()

    application = FastAPI(
        title="URL Shortener",
        version="0.1.0",
        description="Production-style URL shortener built with FastAPI, PostgreSQL, and Redis.",
        lifespan=lifespan,
    )
    application.state.settings = active_settings
    register_exception_handlers(application)

    @application.get("/health", tags=["Health"])
    def health_check() -> dict[str, str]:
        return {"status": "ok"}

    return application


app = create_app()
