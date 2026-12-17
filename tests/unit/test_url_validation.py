"""Unit tests for strict 9-step URL validation, SSRF, and loop checks (T-6, FR-2, NFR-2)."""

import pytest

from url_shortener.core.errors import AppError
from url_shortener.core.security import validate_target_url

TEST_BASE_URL = "https://sho.rt"


@pytest.mark.parametrize(
    ("raw_url", "expected_url"),
    [
        ("https://example.com/a/b?x=1#top", "https://example.com/a/b?x=1#top"),
        ("http://Example.COM/Path", "http://Example.COM/Path"),
        ("  https://example.com/trimmed  ", "https://example.com/trimmed"),
        ("https://example.com:8443/port", "https://example.com:8443/port"),
        ("https://93.184.216.34/public", "https://93.184.216.34/public"),
        ("https://example.com/" + "a" * 2028, "https://example.com/" + "a" * 2028),
    ],
)
def test_validate_target_url_accepts_valid_urls(raw_url: str, expected_url: str) -> None:
    """T-6 / FR-2: Valid http/https URLs are trimmed and accepted."""
    assert validate_target_url(raw_url, base_url=TEST_BASE_URL) == expected_url


@pytest.mark.parametrize(
    ("raw_url", "expected_code"),
    [
        ("", "VALIDATION_ERROR"),
        ("   ", "VALIDATION_ERROR"),
        ("https://example.com/" + "a" * 2029, "URL_TOO_LONG"),
        ("https://example.com/" + "a" * 2040, "URL_TOO_LONG"),
        ("https://example.com/has space", "INVALID_URL"),
        ("https://example.com/bad\nline", "INVALID_URL"),
        ("https://example.com/bad\ttab", "INVALID_URL"),
        ("https://example.com/bad\x00null", "INVALID_URL"),
        ("https://example.com/café", "INVALID_URL"),
        ("not-a-url", "INVALID_URL"),
        ("https://user:pass@example.com/", "INVALID_URL"),
        ("https://user@example.com/", "INVALID_URL"),
        ("https:///missing-host", "INVALID_URL"),
        ("https://[::1/bad-bracket", "INVALID_URL"),
        ("https://example.com:99999/bad-port", "INVALID_URL"),
        ("ftp://example.com/file", "INVALID_URL_SCHEME"),
        ("javascript:alert(1)", "INVALID_URL_SCHEME"),
        ("data:text/plain,hello", "INVALID_URL_SCHEME"),
        ("https://sho.rt/abc123", "REDIRECT_LOOP_DETECTED"),
        ("https://SHO.RT:443/abc123", "REDIRECT_LOOP_DETECTED"),
        ("https://sho.rt./abc123", "REDIRECT_LOOP_DETECTED"),
        ("http://localhost:8000/test", "FORBIDDEN_TARGET_HOST"),
        ("http://localhost./test", "FORBIDDEN_TARGET_HOST"),
        ("http://sub.localhost/test", "FORBIDDEN_TARGET_HOST"),
        ("http://127.0.0.1/admin", "FORBIDDEN_TARGET_HOST"),
        ("http://[::1]/admin", "FORBIDDEN_TARGET_HOST"),
        ("http://[::ffff:127.0.0.1]/admin", "FORBIDDEN_TARGET_HOST"),
        ("http://10.0.0.5/internal", "FORBIDDEN_TARGET_HOST"),
        ("http://172.16.0.1/internal", "FORBIDDEN_TARGET_HOST"),
        ("http://169.254.169.254/latest/meta-data/", "FORBIDDEN_TARGET_HOST"),
        ("http://192.168.1.1/", "FORBIDDEN_TARGET_HOST"),
        ("http://224.0.0.1/", "FORBIDDEN_TARGET_HOST"),
        ("http://[fe80::1]/", "FORBIDDEN_TARGET_HOST"),
        ("http://0.0.0.0/", "FORBIDDEN_TARGET_HOST"),
    ],
)
def test_validate_target_url_rejects_with_deterministic_error_code(
    raw_url: str, expected_code: str
) -> None:
    """T-6 / FR-2 / NFR-2: Every invalid/unsafe input produces its exact documented error code."""
    with pytest.raises(AppError) as exc_info:
        validate_target_url(raw_url, base_url=TEST_BASE_URL)

    assert exc_info.value.status_code == 422
    assert exc_info.value.code == expected_code


def test_validate_target_url_precedence_loop_before_private_ip() -> None:
    """T-6 / FR-2 step 8: Self-loop check takes precedence over private-IP check."""
    with pytest.raises(AppError) as exc_info:
        validate_target_url("http://localhost:8000/abc", base_url="http://localhost:8000")

    assert exc_info.value.code == "REDIRECT_LOOP_DETECTED"


def test_validate_target_url_allows_private_ips_when_disabled() -> None:
    """T-6: Private host check respects block_private_ips=False."""
    assert (
        validate_target_url(
            "http://localhost:9000/local-test",
            base_url="http://localhost:8000",
            block_private_ips=False,
        )
        == "http://localhost:9000/local-test"
    )
