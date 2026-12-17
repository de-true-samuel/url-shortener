"""Shared FastAPI dependencies for configuration and request guards."""

import ipaddress
from typing import Annotated, cast

from fastapi import Depends, Request, Response
from redis import Redis

from url_shortener.core.config import Settings
from url_shortener.db.redis import get_redis
from url_shortener.services.rate_limit import enforce_rate_limit


def get_app_settings(request: Request) -> Settings:
    """Return the active Settings attached to FastAPI application state."""
    return cast(Settings, request.app.state.settings)


def _first_valid_ip(candidates: list[str]) -> str | None:
    for candidate in candidates:
        try:
            ipaddress.ip_address(candidate)
            return candidate
        except ValueError:
            continue
    return None


def extract_client_ip(
    request: Request,
    *,
    trust_proxy_headers: bool,
    trusted_proxy_hops: int,
) -> str:
    """Extract caller IP safely, taking X-Forwarded-For from the right when proxy-trusted."""
    client_host = (
        request.client.host if request.client is not None and request.client.host else None
    )
    fallback = client_host or "unknown"
    if not trust_proxy_headers:
        return fallback

    raw_xff = request.headers.get("x-forwarded-for", "")
    ips = [part.strip() for part in raw_xff.split(",") if part.strip()]
    hops = max(1, trusted_proxy_hops)

    if len(ips) >= hops:
        candidate = ips[-hops]
        try:
            ipaddress.ip_address(candidate)
            return candidate
        except ValueError:
            return fallback

    if client_host is not None:
        return client_host
    return _first_valid_ip(ips) or "unknown"


def enforce_create_link_rate_limit(
    request: Request,
    response: Response,
    redis_client: Annotated[Redis | None, Depends(get_redis)],
    settings: Annotated[Settings, Depends(get_app_settings)],
) -> None:
    """FastAPI dependency enforcing sliding-window rate limits on POST /api/links."""
    client_ip = extract_client_ip(
        request,
        trust_proxy_headers=settings.trust_proxy_headers,
        trusted_proxy_hops=settings.trusted_proxy_hops,
    )
    headers = enforce_rate_limit(
        redis_client,
        scope="ip",
        identifier=client_ip,
        limit=settings.rate_limit_anon_per_window,
        window_seconds=settings.rate_limit_window_seconds,
    )
    request.state.rate_limit_headers = headers
    response.headers.update(headers)
