"""Pydantic response schemas for GET /health dependency probes (T-14, FR-10)."""

from typing import Literal

from pydantic import BaseModel

DependencyStatus = Literal["up", "down"]
OverallHealthStatus = Literal["ok", "degraded", "unhealthy"]


class HealthChecks(BaseModel):
    """Individual dependency probe statuses."""

    postgres: DependencyStatus
    redis: DependencyStatus


class HealthResponse(BaseModel):
    """Operational health response returned directly (exempt from API ErrorResponse)."""

    status: OverallHealthStatus
    checks: HealthChecks
