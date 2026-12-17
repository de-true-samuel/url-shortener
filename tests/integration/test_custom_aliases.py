"""Integration tests for custom aliases, reserved words, and collisions (T-7, FR-3)."""

import pytest
from fastapi.testclient import TestClient


def test_custom_alias_create_and_redirect(client: TestClient) -> None:
    """T-7 / FR-3 AC-3.1: Valid unused custom_alias creates link and redirects."""
    resp = client.post(
        "/api/links",
        json={
            "target_url": "https://example.com/resume",
            "custom_alias": "my-resume_2026",
        },
    )

    assert resp.status_code == 201
    body = resp.json()
    assert body["code"] == "my-resume_2026"
    assert body["short_url"] == "http://localhost:8000/my-resume_2026"

    redirect_resp = client.get("/my-resume_2026", follow_redirects=False)
    assert redirect_resp.status_code == 302
    assert redirect_resp.headers["location"] == "https://example.com/resume"


def test_custom_alias_is_case_sensitive_and_rejects_exact_duplicates(client: TestClient) -> None:
    """T-7 / FR-3 AC-3.2: Exact duplicates return 409; differing case is distinct."""
    first = client.post(
        "/api/links",
        json={"target_url": "https://example.com/lower", "custom_alias": "my-resume"},
    )
    assert first.status_code == 201

    different_case = client.post(
        "/api/links",
        json={"target_url": "https://example.com/upper", "custom_alias": "My-Resume"},
    )
    assert different_case.status_code == 201
    assert different_case.json()["code"] == "My-Resume"

    duplicate = client.post(
        "/api/links",
        json={"target_url": "https://example.com/overwrite", "custom_alias": "my-resume"},
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "ALIAS_ALREADY_TAKEN"

    # Original link was NOT overwritten
    redirect_resp = client.get("/my-resume", follow_redirects=False)
    assert redirect_resp.status_code == 302
    assert redirect_resp.headers["location"] == "https://example.com/lower"


@pytest.mark.parametrize(
    ("alias", "expected_code"),
    [
        ("api", "RESERVED_ALIAS"),
        ("API", "RESERVED_ALIAS"),
        ("health", "RESERVED_ALIAS"),
        ("openapi.json", "RESERVED_ALIAS"),
        ("ab", "INVALID_ALIAS"),
        ("a" * 33, "INVALID_ALIAS"),
        ("bad/path", "INVALID_ALIAS"),
        ("", "INVALID_ALIAS"),
    ],
)
def test_custom_alias_rejects_reserved_and_invalid_inputs(
    client: TestClient, alias: str, expected_code: str
) -> None:
    """T-7 / FR-3 AC-3.3, AC-3.4: Reserved and invalid aliases return 422 with exact code."""
    resp = client.post(
        "/api/links",
        json={"target_url": "https://example.com/target", "custom_alias": alias},
    )
    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == expected_code


def test_auto_generated_code_skips_previously_claimed_custom_alias(client: TestClient) -> None:
    """T-7 / FR-3 AC-3.5: Auto Base62 generation skips a code already taken by a custom alias."""
    # Note: 1_000_000 encodes to "4c92" and 1_000_001 encodes to "4c93".
    # Creating a custom alias uses seq 1_000_000 ("4c92")? Even better: claim "4c93" first
    # (uses seq 1_000_000), so the very next auto-generated call draws 1_000_001 ("4c93")
    # and MUST skip "4c93" cleanly to return "4c94"!
    claim = client.post(
        "/api/links",
        json={"target_url": "https://example.com/claimed", "custom_alias": "4c93"},
    )
    assert claim.status_code == 201
    assert claim.json()["code"] == "4c93"

    auto = client.post(
        "/api/links",
        json={"target_url": "https://example.com/auto"},
    )
    assert auto.status_code == 201
    assert auto.json()["code"] == "4c94"
