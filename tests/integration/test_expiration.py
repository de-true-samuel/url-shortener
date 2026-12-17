"""Integration tests for UTC link expiration and 410 Gone responses (T-8, FR-4, NFR-5)."""

from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from url_shortener.db.models import Link


def test_create_link_normalizes_future_timezone_offset_to_utc(
    client: TestClient, db_session: Session
) -> None:
    """T-8 / FR-4 AC-4.1: Future timezone-aware expires_at is normalized and stored in UTC."""
    resp = client.post(
        "/api/links",
        json={
            "target_url": "https://example.com/timed",
            "expires_at": "2030-01-01T12:00:00+02:00",
        },
    )

    assert resp.status_code == 201
    body = resp.json()
    assert body["expires_at"] == "2030-01-01T10:00:00Z"
    assert body["is_expired"] is False

    row = db_session.execute(select(Link).where(Link.code == body["code"])).scalar_one()
    assert row.expires_at == datetime(2030, 1, 1, 10, 0, tzinfo=UTC)

    redirect_resp = client.get(f"/{body['code']}", follow_redirects=False)
    assert redirect_resp.status_code == 302
    assert redirect_resp.headers["location"] == "https://example.com/timed"


@pytest.mark.parametrize(
    ("raw_expires", "expected_code"),
    [
        ("2030-01-01T12:00:00", "INVALID_EXPIRATION"),
        ("2020-01-01T00:00:00Z", "INVALID_EXPIRATION"),
        ("not-a-date", "VALIDATION_ERROR"),
    ],
)
def test_create_link_rejects_naive_past_and_invalid_expiration(
    client: TestClient,
    db_session: Session,
    raw_expires: str,
    expected_code: str,
) -> None:
    """T-8 / FR-4 AC-4.2, AC-4.3: Naive, past, or malformed expires_at saves nothing."""
    resp = client.post(
        "/api/links",
        json={"target_url": "https://example.com/bad-expiry", "expires_at": raw_expires},
    )

    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == expected_code
    assert db_session.scalar(select(func.count(Link.id))) == 0


def test_redirect_to_expired_link_returns_410_without_location_header(
    client: TestClient, db_session: Session
) -> None:
    """T-8 / FR-4 AC-4.4: Expired link returns 410 LINK_EXPIRED and no Location header."""
    expired_link = Link(
        code="old1",
        target_url="https://example.com/expired",
        expires_at=datetime.now(UTC) - timedelta(seconds=5),
    )
    db_session.add(expired_link)
    db_session.commit()

    resp = client.get("/old1", follow_redirects=False)

    assert resp.status_code == 410
    assert resp.json()["error"]["code"] == "LINK_EXPIRED"
    assert "location" not in resp.headers
