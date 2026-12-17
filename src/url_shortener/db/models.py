"""SQLAlchemy ORM models for api_keys and links tables."""

from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, Identity, Index, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from url_shortener.db.base import Base


class ApiKey(Base):
    """Hashed API keys used for authenticating API consumers."""

    __tablename__ = "api_keys"

    id: Mapped[int] = mapped_column(
        BigInteger,
        Identity(always=False),
        primary_key=True,
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    key_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    revoked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    links: Mapped[list[Link]] = relationship(back_populates="api_key")

    __table_args__ = (Index("ix_api_keys_key_hash", "key_hash", unique=True),)


class Link(Base):
    """Shortened URL records persisted in PostgreSQL."""

    __tablename__ = "links"

    id: Mapped[int] = mapped_column(
        BigInteger,
        Identity(always=False, start=1_000_000),
        primary_key=True,
    )
    code: Mapped[str] = mapped_column(String(32), nullable=False)
    target_url: Mapped[str] = mapped_column(String(2048), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    api_key_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("api_keys.id", ondelete="SET NULL"),
        nullable=True,
    )

    api_key: Mapped[ApiKey | None] = relationship(back_populates="links")

    __table_args__ = (
        Index("ix_links_code", "code", unique=True),
        Index("ix_links_api_key_id", "api_key_id"),
    )
