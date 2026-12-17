"""Unit tests for proxy-aware, anti-spoofing client IP extraction (T-10, FR-8)."""

from starlette.requests import Request

from url_shortener.api.dependencies import extract_client_ip


def _make_request(
    *,
    client_host: str | None = "127.0.0.1",
    forwarded_for: str | None = None,
) -> Request:
    headers: list[tuple[bytes, bytes]] = []
    if forwarded_for is not None:
        headers.append((b"x-forwarded-for", forwarded_for.encode("latin-1")))
    scope = {
        "type": "http",
        "method": "POST",
        "path": "/api/links",
        "headers": headers,
        "client": (client_host, 12345) if client_host is not None else None,
    }
    return Request(scope)


def test_extract_client_ip_ignores_xff_when_proxy_headers_untrusted() -> None:
    req = _make_request(client_host="10.0.0.2", forwarded_for="203.0.113.50")
    assert extract_client_ip(req, trust_proxy_headers=False, trusted_proxy_hops=1) == "10.0.0.2"


def test_extract_client_ip_selects_rightmost_hop_and_blocks_spoofed_leftmost_ip() -> None:
    req = _make_request(
        client_host="10.0.0.2",
        forwarded_for="198.51.100.99, 203.0.113.50",
    )
    assert extract_client_ip(req, trust_proxy_headers=True, trusted_proxy_hops=1) == "203.0.113.50"


def test_extract_client_ip_supports_multiple_trusted_proxy_hops() -> None:
    req = _make_request(
        client_host="10.0.0.2",
        forwarded_for="198.51.100.99, 203.0.113.50, 172.16.0.10",
    )
    assert extract_client_ip(req, trust_proxy_headers=True, trusted_proxy_hops=2) == "203.0.113.50"


def test_extract_client_ip_falls_back_safely_when_xff_missing_or_short() -> None:
    missing_xff = _make_request(client_host="10.0.0.2", forwarded_for=None)
    assert (
        extract_client_ip(missing_xff, trust_proxy_headers=True, trusted_proxy_hops=1) == "10.0.0.2"
    )

    short_xff = _make_request(client_host="10.0.0.2", forwarded_for="203.0.113.50")
    assert (
        extract_client_ip(short_xff, trust_proxy_headers=True, trusted_proxy_hops=2) == "10.0.0.2"
    )

    no_client_short = _make_request(client_host=None, forwarded_for="203.0.113.50")
    assert (
        extract_client_ip(no_client_short, trust_proxy_headers=True, trusted_proxy_hops=2)
        == "203.0.113.50"
    )

    malformed_xff = _make_request(client_host="10.0.0.2", forwarded_for="not-an-ip")
    assert (
        extract_client_ip(malformed_xff, trust_proxy_headers=True, trusted_proxy_hops=1)
        == "10.0.0.2"
    )
