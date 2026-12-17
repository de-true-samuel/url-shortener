"""FastAPI application factory and module entrypoint."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from url_shortener.api.routes.health import router as health_router
from url_shortener.api.routes.links import router as links_router
from url_shortener.api.routes.redirect import router as redirect_router
from url_shortener.api.routes.web import router as web_router
from url_shortener.core.config import Settings, get_settings
from url_shortener.core.errors import register_exception_handlers
from url_shortener.core.logging import configure_logging
from url_shortener.db.redis import create_redis_client
from url_shortener.db.session import create_db_engine, create_session_factory


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure the FastAPI app without performing I/O at import time."""
    active_settings = settings or get_settings()
    configure_logging(active_settings.log_level)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        engine = create_db_engine(active_settings.database_url)
        redis_client = create_redis_client(active_settings.redis_url)
        app.state.settings = active_settings
        app.state.db_engine = engine
        app.state.session_factory = create_session_factory(engine)
        app.state.redis_client = redis_client
        try:
            yield
        finally:
            redis_client.close()
            engine.dispose()

    application = FastAPI(
        title="URL Shortener",
        version="0.1.0",
        description="Production-style URL shortener built with FastAPI, PostgreSQL, and Redis.",
        openapi_tags=[
            {"name": "Links", "description": "Short link creation, inspection, and deletion."},
            {"name": "Redirect", "description": "Fast cache-aside HTTP 302 redirect resolution."},
            {"name": "Health", "description": "PostgreSQL and Redis readiness probes."},
            {"name": "Web UI", "description": "Zero-framework static HTML + JS shortener UI."},
        ],
        lifespan=lifespan,
    )
    application.state.settings = active_settings
    register_exception_handlers(application)

    application.include_router(health_router)
    application.include_router(links_router)
    application.include_router(web_router)
    # Mount catch-all redirect route LAST so it never shadows /, /health, /docs, or /api/*.
    application.include_router(redirect_router)

    return application


app = create_app()
