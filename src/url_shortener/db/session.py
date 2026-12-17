"""SQLAlchemy engine, session factory, and FastAPI DB dependency."""

from collections.abc import Generator
from typing import cast

from fastapi import Request
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from url_shortener.core.logging import get_logger

logger = get_logger("url_shortener.db.session")


def create_db_engine(database_url: str) -> Engine:
    """Create a synchronous SQLAlchemy Engine with pre-ping enabled."""
    return create_engine(database_url, pool_pre_ping=True)


def create_session_factory(engine: Engine) -> sessionmaker[Session]:
    """Create a sessionmaker bound to the provided Engine."""
    return sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def get_db(request: Request) -> Generator[Session]:
    """FastAPI dependency yielding a request-scoped SQLAlchemy Session."""
    session_factory = cast(sessionmaker[Session], request.app.state.session_factory)
    session = session_factory()
    try:
        yield session
    finally:
        session.close()


def ping_db(db: Session | None) -> bool:
    """Return True if PostgreSQL executes SELECT 1 cleanly, else log warning and return False."""
    if db is None:
        return False
    try:
        db.execute(text("SELECT 1"))
        return True
    except SQLAlchemyError as exc:
        logger.warning("postgres_ping_failed err=%s", exc)
        return False
