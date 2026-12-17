"""Integration tests for PostgreSQL schema, indexes, and identity sequence (T-4, NFR-5)."""

from datetime import UTC, datetime

from sqlalchemy import Engine, inspect, text
from sqlalchemy.orm import Session

from url_shortener.db.models import ApiKey, Link


def test_tables_indexes_and_timestamptz_columns(clean_db: Engine) -> None:
    """T-4 / NFR-5: Verify tables, unique indexes, and timezone-aware timestamp columns."""
    inspector = inspect(clean_db)
    tables = set(inspector.get_table_names(schema="public"))
    assert {"api_keys", "links", "alembic_version"}.issubset(tables)

    api_key_indexes = {idx["name"]: idx for idx in inspector.get_indexes("api_keys")}
    assert "ix_api_keys_key_hash" in api_key_indexes
    assert api_key_indexes["ix_api_keys_key_hash"]["unique"] is True

    link_indexes = {idx["name"]: idx for idx in inspector.get_indexes("links")}
    assert "ix_links_code" in link_indexes
    assert link_indexes["ix_links_code"]["unique"] is True
    assert "ix_links_api_key_id" in link_indexes

    with clean_db.connect() as conn:
        rows = conn.execute(
            text(
                """
                SELECT table_name, column_name, data_type
                FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND table_name IN ('api_keys', 'links')
                  AND column_name IN ('created_at', 'revoked_at', 'expires_at')
                """
            )
        ).fetchall()

    column_types = {(r[0], r[1]): r[2] for r in rows}
    assert column_types == {
        ("api_keys", "created_at"): "timestamp with time zone",
        ("api_keys", "revoked_at"): "timestamp with time zone",
        ("links", "created_at"): "timestamp with time zone",
        ("links", "expires_at"): "timestamp with time zone",
    }


def test_links_identity_starts_and_resets_at_1000000(clean_db: Engine) -> None:
    """T-4 / ADR-002: Identity sequence starts and TRUNCATE-resets at 1,000,000."""
    with clean_db.begin() as conn:
        first_id = conn.execute(
            text("SELECT nextval(pg_get_serial_sequence('links', 'id'))")
        ).scalar_one()
        second_id = conn.execute(
            text("SELECT nextval(pg_get_serial_sequence('links', 'id'))")
        ).scalar_one()
        assert first_id == 1_000_000
        assert second_id == 1_000_001

        conn.execute(text("TRUNCATE TABLE links, api_keys RESTART IDENTITY"))
        reset_id = conn.execute(
            text("SELECT nextval(pg_get_serial_sequence('links', 'id'))")
        ).scalar_one()
        assert reset_id == 1_000_000


def test_orm_models_round_trip_and_fk_set_null(db_session: Session) -> None:
    """T-4 / NFR-5: ApiKey and Link ORM models persist UTC timestamps and ON DELETE SET NULL."""
    api_key = ApiKey(name="test-key", key_hash="a" * 64)
    db_session.add(api_key)
    db_session.flush()

    link = Link(
        code="4c92",
        target_url="https://example.com/article",
        expires_at=datetime(2030, 1, 1, tzinfo=UTC),
        api_key_id=api_key.id,
    )
    db_session.add(link)
    db_session.commit()

    assert link.id >= 1_000_000
    assert link.created_at.tzinfo is not None

    db_session.delete(api_key)
    db_session.commit()
    db_session.refresh(link)
    assert link.api_key_id is None
