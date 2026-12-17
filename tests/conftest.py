"""Shared pytest fixtures for isolated PostgreSQL integration tests (T-4, T-5)."""

from collections.abc import Generator
from pathlib import Path
from urllib.parse import urlsplit

import pytest
from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from fastapi.testclient import TestClient
from redis import Redis
from sqlalchemy import Engine, text
from sqlalchemy.orm import Session, sessionmaker

from url_shortener.core.config import Settings
from url_shortener.db.redis import create_redis_client
from url_shortener.db.session import create_db_engine, create_session_factory
from url_shortener.main import create_app

PROJECT_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def test_settings() -> Settings:
    """Load test settings and guard that TEST_DATABASE_URL targets a *_test database."""
    settings = Settings()
    db_name = urlsplit(settings.test_database_url).path.lstrip("/")
    if not db_name.endswith("_test"):
        raise RuntimeError(
            f"Refusing to run integration tests against non-test database: {db_name!r}"
        )
    return settings


@pytest.fixture(scope="session")
def migrated_db_engine(test_settings: Settings) -> Generator[Engine]:
    """Run Alembic migrations once per session against TEST_DATABASE_URL."""
    alembic_cfg = Config(str(PROJECT_ROOT / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(PROJECT_ROOT / "alembic"))
    alembic_cfg.set_main_option("sqlalchemy.url", test_settings.test_database_url)
    command.upgrade(alembic_cfg, "head")

    engine = create_db_engine(test_settings.test_database_url)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture()
def clean_db(migrated_db_engine: Engine) -> Generator[Engine]:
    """Truncate tables and reset identity sequences cleanly around each test."""
    with migrated_db_engine.begin() as conn:
        conn.execute(text("TRUNCATE TABLE links, api_keys RESTART IDENTITY"))
    yield migrated_db_engine
    with migrated_db_engine.begin() as conn:
        conn.execute(text("TRUNCATE TABLE links, api_keys RESTART IDENTITY"))


@pytest.fixture()
def db_session(clean_db: Engine) -> Generator[Session]:
    """Provide an isolated SQLAlchemy Session bound to TEST_DATABASE_URL."""
    session_factory: sessionmaker[Session] = create_session_factory(clean_db)
    session = session_factory()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def clean_redis(test_settings: Settings) -> Generator[Redis]:
    """Flush the isolated test Redis DB (/1) cleanly around each test."""
    redis_path = urlsplit(test_settings.test_redis_url).path or "/0"
    if redis_path == "/0":
        raise RuntimeError(
            "Refusing to run integration tests against Redis DB 0: "
            f"{test_settings.test_redis_url!r}"
        )
    redis_client = create_redis_client(test_settings.test_redis_url)
    try:
        redis_client.flushdb()
        yield redis_client
        redis_client.flushdb()
    finally:
        redis_client.close()


@pytest.fixture()
def app_with_state(clean_db: Engine, clean_redis: Redis, test_settings: Settings) -> FastAPI:
    """Create the FastAPI app configured for isolated test Postgres and Redis."""
    app_settings = test_settings.model_copy(
        update={
            "app_env": "test",
            "database_url": test_settings.test_database_url,
            "redis_url": test_settings.test_redis_url,
        }
    )
    return create_app(app_settings)


@pytest.fixture()
def client(app_with_state: FastAPI) -> Generator[TestClient]:
    """Provide a FastAPI TestClient wired to the isolated test DB and Redis."""
    with TestClient(app_with_state) as test_client:
        yield test_client
