"""Operational health-check route probing PostgreSQL and Redis (T-14, FR-10)."""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse
from redis import Redis
from sqlalchemy.orm import Session

from url_shortener.db.redis import get_redis, ping_redis
from url_shortener.db.session import get_db, ping_db
from url_shortener.schemas.health import HealthChecks, HealthResponse

router = APIRouter(tags=["Health"])


@router.get(
    "/health",
    response_model=HealthResponse,
    responses={
        status.HTTP_200_OK: {
            "model": HealthResponse,
            "description": "Service is healthy (ok) or running with Postgres only (degraded).",
        },
        status.HTTP_503_SERVICE_UNAVAILABLE: {
            "model": HealthResponse,
            "description": "PostgreSQL is unreachable (unhealthy).",
        },
    },
)
def health_check(
    db: Annotated[Session, Depends(get_db)],
    redis_client: Annotated[Redis | None, Depends(get_redis)],
) -> HealthResponse | JSONResponse:
    """Probe PostgreSQL and Redis readiness without exposing internal tracebacks."""
    pg_up = ping_db(db)
    redis_up = ping_redis(redis_client)

    checks = HealthChecks(
        postgres="up" if pg_up else "down",
        redis="up" if redis_up else "down",
    )
    if not pg_up:
        unhealthy = HealthResponse(status="unhealthy", checks=checks)
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content=unhealthy.model_dump(),
        )

    overall: Literal["ok", "degraded"] = "ok" if redis_up else "degraded"
    return HealthResponse(status=overall, checks=checks)
