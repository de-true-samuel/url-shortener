"""Shared FastAPI dependencies for configuration and request guards."""

import ipaddress
from typing import Annotated, cast

from fastapi import Depends, Request, Response
from fastapi.security import APIKeyHeader
from redis import Redis
from sqlalchemy.orm import Session

from url_shortener.core.config import Settings
from url_shortener.core.errors import AppError
from url_shortener.db.models import ApiKey
from url_shortener.db.redis import get_redis
from url_shortener.db.session import get_db
from url_shortener.services.auth import authenticate_api_key
from url_shortener.services.rate_limit import enforce_rate_limit

api_key_header_scheme = APIKeyHeader(name="X-API-Key", auto_error=False)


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


def get_optional_api_key(
    request: Request,
    _header_doc: Annotated[str | None, Depends(api_key_header_scheme)],
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_app_settings)],
) -> ApiKey | None:
    """Authenticate X-API-Key when header is present; never downgrade empty/bad keys."""
    raw_api_key = request.headers.get("x-api-key")
    if raw_api_key is None:
        return None
    return authenticate_api_key(db, raw_api_key, pepper=settings.api_key_pepper)


def get_required_api_key(
    request: Request,
    _header_doc: Annotated[str | None, Depends(api_key_header_scheme)],
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_app_settings)],
) -> ApiKey:
    """Require a valid, non-revoked X-API-Key header or raise 401 UNAUTHORIZED."""
    raw_api_key = request.headers.get("x-api-key")
    if raw_api_key is None:
        raise AppError(
            status_code=401,
            code="UNAUTHORIZED",
            message="Missing API key.",
        )
    return authenticate_api_key(db, raw_api_key, pepper=settings.api_key_pepper)


def _apply_rate_limit(
    *,
    request: Request,
    response: Response,
    redis_client: Redis | None,
    scope: str,
    identifier: str,
    limit: int,
    window_seconds: int,
) -> None:
    headers = enforce_rate_limit(
        redis_client,
        scope=scope,
        identifier=identifier,
        limit=limit,
        window_seconds=window_seconds,
    )
    request.state.rate_limit_headers = headers
    response.headers.update(headers)


def enforce_create_link_rate_limit(
    request: Request,
    response: Response,
    api_key: Annotated[ApiKey | None, Depends(get_optional_api_key)],
    redis_client: Annotated[Redis | None, Depends(get_redis)],
    settings: Annotated[Settings, Depends(get_app_settings)],
) -> ApiKey | None:
    """Enforce auth-first sliding-window rate limits (key tier or anon IP) on POST /api/links."""
    if api_key is not None:
        _apply_rate_limit(
            request=request,
            response=response,
            redis_client=redis_client,
            scope="key",
            identifier=str(api_key.id),
            limit=settings.rate_limit_api_key_per_window,
            window_seconds=settings.rate_limit_window_seconds,
        )
        return api_key

    client_ip = extract_client_ip(
        request,
        trust_proxy_headers=settings.trust_proxy_headers,
        trusted_proxy_hops=settings.trusted_proxy_hops,
    )
    _apply_rate_limit(
        request=request,
        response=response,
        redis_client=redis_client,
        scope="ip",
        identifier=client_ip,
        limit=settings.rate_limit_anon_per_window,
        window_seconds=settings.rate_limit_window_seconds,
    )
    return None


def enforce_authenticated_rate_limit(
    request: Request,
    response: Response,
    api_key: Annotated[ApiKey, Depends(get_required_api_key)],
    redis_client: Annotated[Redis | None, Depends(get_redis)],
    settings: Annotated[Settings, Depends(get_app_settings)],
) -> ApiKey:
    """Enforce auth-first per-key sliding-window rate limits on authenticated routes."""
    _apply_rate_limit(
        request=request,
        response=response,
        redis_client=redis_client,
        scope="key",
        identifier=str(api_key.id),
        limit=settings.rate_limit_api_key_per_window,
        window_seconds=settings.rate_limit_window_seconds,
    )
    return api_key
