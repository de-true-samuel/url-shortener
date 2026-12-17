"""Integration tests for X-API-Key auth, key rate-limit tier, and CLI (T-11, FR-7, NFR-3)."""

import logging
import re

import pytest
from fastapi.testclient import TestClient
from redis import Redis
from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from url_shortener.cli import main as cli_main
from url_shortener.core.config import Settings
from url_shortener.db.models import ApiKey, Link
from url_shortener.main import create_app


def _extract_raw_key(output: str) -> str:
    match = re.search(r"(sk_[A-Za-z0-9_-]+)", output)
    assert match is not None, f"Expected sk_... key in CLI output, got: {output!r}"
    return match.group(1)


def test_cli_create_and_revoke_key_lifecycle(
    clean_db: Engine,
    db_session: Session,
    test_settings: Settings,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """T-11 / FR-7 AC-7.1, AC-7.2: CLI stores only key_hash and handles ambiguity on revoke."""
    monkeypatch.setenv("DATABASE_URL", test_settings.test_database_url)
    monkeypatch.setenv("API_KEY_PEPPER", test_settings.api_key_pepper)

    exit_code = cli_main(["create-key", "--name", "demo-client"])
    assert exit_code == 0
    out1 = capsys.readouterr().out
    raw_key_1 = _extract_raw_key(out1)

    row_1 = db_session.execute(select(ApiKey).where(ApiKey.name == "demo-client")).scalar_one()
    assert len(row_1.key_hash) == 64
    assert row_1.key_hash != raw_key_1
    assert raw_key_1 not in row_1.key_hash
    assert row_1.revoked_at is None

    # Create a second key with duplicate name to verify ambiguous --name fails safely.
    assert cli_main(["create-key", "--name", "demo-client"]) == 0
    out2 = capsys.readouterr().out
    raw_key_2 = _extract_raw_key(out2)
    assert raw_key_2 != raw_key_1

    ambiguous_exit = cli_main(["revoke-key", "--name", "demo-client"])
    ambiguous_err = capsys.readouterr().err
    assert ambiguous_exit != 0
    assert str(row_1.id) in ambiguous_err

    # Revoke first key explicitly by --id.
    assert cli_main(["revoke-key", "--id", str(row_1.id)]) == 0
    db_session.expire_all()
    refreshed_1 = db_session.get(ApiKey, row_1.id)
    assert refreshed_1 is not None
    assert refreshed_1.revoked_at is not None

    # Unambiguous unique name succeeds.
    assert cli_main(["create-key", "--name", "unique-cli-key"]) == 0
    capsys.readouterr()
    assert cli_main(["revoke-key", "--name", "unique-cli-key"]) == 0


def test_api_key_auth_order_quota_isolation_and_zero_secret_logs(
    clean_db: Engine,
    clean_redis: Redis,
    db_session: Session,
    test_settings: Settings,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """T-11 / FR-7, FR-8, NFR-3: Auth-before-limit ordering, key quota, and zero secret logs."""
    monkeypatch.setenv("DATABASE_URL", test_settings.test_database_url)
    monkeypatch.setenv("API_KEY_PEPPER", "")

    assert cli_main(["create-key", "--name", "alpha"]) == 0
    raw_alpha = _extract_raw_key(capsys.readouterr().out)
    assert cli_main(["create-key", "--name", "beta"]) == 0
    raw_beta = _extract_raw_key(capsys.readouterr().out)
    assert cli_main(["create-key", "--name", "to-revoke"]) == 0
    raw_revoked = _extract_raw_key(capsys.readouterr().out)
    revoked_row = db_session.execute(select(ApiKey).where(ApiKey.name == "to-revoke")).scalar_one()
    assert cli_main(["revoke-key", "--id", str(revoked_row.id)]) == 0
    capsys.readouterr()

    alpha_row = db_session.execute(select(ApiKey).where(ApiKey.name == "alpha")).scalar_one()

    app = create_app(
        test_settings.model_copy(
            update={
                "app_env": "test",
                "database_url": test_settings.test_database_url,
                "redis_url": test_settings.test_redis_url,
                "api_key_pepper": "",
                "rate_limit_anon_per_window": 1,
                "rate_limit_api_key_per_window": 3,
                "rate_limit_window_seconds": 60,
                "trust_proxy_headers": True,
                "trusted_proxy_hops": 1,
            }
        )
    )

    with TestClient(app) as client, caplog.at_level(logging.DEBUG):
        # 1. Invalid / empty / whitespace / revoked headers return 401 BEFORE consuming IP quota.
        for bad_key in ("", "   ", "sk_nonexistent_token", raw_revoked):
            unauthorized = client.post(
                "/api/links",
                headers={"X-API-Key": bad_key, "X-Forwarded-For": "203.0.113.5"},
                json={"target_url": "https://example.com/unauth"},
            )
            assert unauthorized.status_code == 401
            assert unauthorized.json()["error"]["code"] == "UNAUTHORIZED"

        assert clean_redis.zcard("rl:ip:203.0.113.5") == 0

        # 2. Anonymous request succeeds (api_key_id=NULL) and uses IP quota (limit=1).
        anon_ok = client.post(
            "/api/links",
            headers={"X-Forwarded-For": "203.0.113.5"},
            json={"target_url": "https://example.com/anon"},
        )
        assert anon_ok.status_code == 201
        assert anon_ok.headers["X-RateLimit-Limit"] == "1"
        anon_link = db_session.execute(
            select(Link).where(Link.code == anon_ok.json()["code"])
        ).scalar_one()
        assert anon_link.api_key_id is None

        anon_blocked = client.post(
            "/api/links",
            headers={"X-Forwarded-For": "203.0.113.5"},
            json={"target_url": "https://example.com/anon2"},
        )
        assert anon_blocked.status_code == 429

        # 3. Valid X-API-Key works from the same exhausted IP, stores api_key_id, and uses key tier.
        for i in range(3):
            ok = client.post(
                "/api/links",
                headers={"X-API-Key": raw_alpha, "X-Forwarded-For": f"203.0.113.{5 + i}"},
                json={"target_url": f"https://example.com/alpha/{i}"},
            )
            assert ok.status_code == 201
            assert ok.headers["X-RateLimit-Limit"] == "3"
            assert ok.headers["X-RateLimit-Remaining"] == str(2 - i)
            saved = db_session.execute(
                select(Link).where(Link.code == ok.json()["code"])
            ).scalar_one()
            assert saved.api_key_id == alpha_row.id

        alpha_blocked = client.post(
            "/api/links",
            headers={"X-API-Key": raw_alpha, "X-Forwarded-For": "203.0.113.99"},
            json={"target_url": "https://example.com/alpha/over"},
        )
        assert alpha_blocked.status_code == 429
        assert alpha_blocked.json()["error"]["code"] == "RATE_LIMIT_EXCEEDED"

        # 4. Distinct API key beta has its own independent quota.
        beta_ok = client.post(
            "/api/links",
            headers={"X-API-Key": raw_beta, "X-Forwarded-For": "203.0.113.5"},
            json={"target_url": "https://example.com/beta"},
        )
        assert beta_ok.status_code == 201
        assert beta_ok.headers["X-RateLimit-Remaining"] == "2"

        # 5. OpenAPI schema declares X-API-Key security scheme.
        schema = client.get("/openapi.json").json()
        security_schemes = schema.get("components", {}).get("securitySchemes", {})
        assert "APIKeyHeader" in security_schemes
        assert security_schemes["APIKeyHeader"]["name"] == "X-API-Key"

    assert raw_alpha not in caplog.text
    assert raw_beta not in caplog.text
    assert raw_revoked not in caplog.text
