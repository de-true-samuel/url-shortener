"""URL validation, SSRF/loop checks, and API-key cryptographic helpers (T-6, T-11)."""

import hashlib
import hmac
import ipaddress
import secrets
from urllib.parse import SplitResult, urlsplit

from url_shortener.core.errors import AppError

API_KEY_PREFIX = "sk_"
_ALLOWED_SCHEMES = frozenset({"http", "https"})
_DEFAULT_PORTS = {"http": 80, "https": 443}


def generate_api_key() -> str:
    """Generate a high-entropy (256-bit) API key prefixed with sk_."""
    return f"{API_KEY_PREFIX}{secrets.token_urlsafe(32)}"


def hash_api_key(raw_key: str, *, pepper: str = "") -> str:
    """Hash a raw API key into a 64-char hex digest via HMAC-SHA256 or SHA-256."""
    encoded_key = raw_key.encode("utf-8")
    if pepper:
        return hmac.new(pepper.encode("utf-8"), encoded_key, hashlib.sha256).hexdigest()
    return hashlib.sha256(encoded_key).hexdigest()


def _has_forbidden_chars(url: str) -> bool:
    """Return True if url contains whitespace, ASCII control characters, or non-ASCII."""
    if not url.isascii():
        return True
    return any(ch.isspace() or ord(ch) < 0x20 or ord(ch) == 0x7F for ch in url)


def _normalize_host(hostname: str) -> str:
    """Lowercase, strip trailing dots, and unwrap IPv4-mapped IPv6 addresses."""
    host = hostname.lower().rstrip(".")
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return host

    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        return str(ip.ipv4_mapped)
    return str(ip)


def _effective_port(parsed: SplitResult) -> int | None:
    scheme = parsed.scheme.lower()
    if parsed.port is not None:
        return parsed.port
    return _DEFAULT_PORTS.get(scheme)


def _is_forbidden_ip(ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    return (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    )


def validate_target_url(
    raw_url: str,
    *,
    base_url: str,
    max_url_length: int = 2048,
    block_private_ips: bool = True,
) -> str:
    """Validate and trim target_url following the exact 9-step order in SPEC.md FR-2."""
    # 1. Strip whitespace; reject empty
    cleaned = raw_url.strip()
    if not cleaned:
        raise AppError(
            status_code=422,
            code="VALIDATION_ERROR",
            message="Target URL must not be empty.",
        )

    # 2. Max length check
    if len(cleaned) > max_url_length:
        raise AppError(
            status_code=422,
            code="URL_TOO_LONG",
            message=f"Target URL exceeds maximum length of {max_url_length} characters.",
        )

    # 3. Whitespace, control characters, and non-ASCII check
    if _has_forbidden_chars(cleaned):
        raise AppError(
            status_code=422,
            code="INVALID_URL",
            message="Target URL must be ASCII without whitespace or control characters.",
        )

    # 4. Parse URL and verify scheme presence
    try:
        parsed = urlsplit(cleaned)
    except ValueError as exc:
        raise AppError(
            status_code=422,
            code="INVALID_URL",
            message="Target URL is malformed.",
        ) from exc

    if not parsed.scheme:
        raise AppError(
            status_code=422,
            code="INVALID_URL",
            message="Target URL must include an http or https scheme.",
        )

    # 5. Restrict scheme to http/https
    if parsed.scheme.lower() not in _ALLOWED_SCHEMES:
        raise AppError(
            status_code=422,
            code="INVALID_URL_SCHEME",
            message="URL must use http or https scheme.",
        )

    # 6. Verify hostname presence, valid port, and absence of embedded credentials
    if parsed.username is not None or parsed.password is not None:
        raise AppError(
            status_code=422,
            code="INVALID_URL",
            message="Target URL must not contain embedded credentials.",
        )

    try:
        port = _effective_port(parsed)
    except ValueError as exc:
        raise AppError(
            status_code=422,
            code="INVALID_URL",
            message="Target URL contains an invalid port.",
        ) from exc

    if not parsed.hostname:
        raise AppError(
            status_code=422,
            code="INVALID_URL",
            message="Target URL must include a valid host.",
        )

    # 7. Normalize hostname (lowercase, trailing dot stripped, IPv4-mapped IPv6 unwrapped)
    norm_host = _normalize_host(parsed.hostname)
    if not norm_host:
        raise AppError(
            status_code=422,
            code="INVALID_URL",
            message="Target URL must include a valid host.",
        )

    # 8. Redirect-loop check (runs BEFORE private-IP check)
    base_parsed = urlsplit(base_url)
    base_host = _normalize_host(base_parsed.hostname or "")
    base_port = _effective_port(base_parsed)
    if norm_host == base_host and port == base_port:
        raise AppError(
            status_code=422,
            code="REDIRECT_LOOP_DETECTED",
            message="Target URL must not point to this URL shortener.",
        )

    # 9. Private / localhost IP blocking
    if block_private_ips:
        if norm_host == "localhost" or norm_host.endswith(".localhost"):
            raise AppError(
                status_code=422,
                code="FORBIDDEN_TARGET_HOST",
                message="Target host is not allowed.",
            )
        try:
            ip_obj = ipaddress.ip_address(norm_host)
        except ValueError:
            ip_obj = None

        if ip_obj is not None and _is_forbidden_ip(ip_obj):
            raise AppError(
                status_code=422,
                code="FORBIDDEN_TARGET_HOST",
                message="Target IP address range is not allowed.",
            )

    return cleaned
