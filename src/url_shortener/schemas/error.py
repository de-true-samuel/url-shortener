"""Pydantic schemas for the standard API error envelope."""

from typing import Any

from pydantic import BaseModel


class ErrorDetail(BaseModel):
    """Structured error payload inside ErrorResponse."""

    code: str
    message: str
    details: Any = None


class ErrorResponse(BaseModel):
    """Standard JSON error envelope returned for all 4xx/5xx API errors."""

    error: ErrorDetail
