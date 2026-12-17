"""Application error hierarchy and FastAPI exception handlers."""

import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from url_shortener.schemas.error import ErrorDetail, ErrorResponse

logger = logging.getLogger("url_shortener.errors")


class AppError(Exception):
    """Domain or HTTP-level error mapped deterministically to the standard error envelope."""

    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        details: Any = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = details
        self.headers = headers


def _error_json_response(
    status_code: int,
    code: str,
    message: str,
    details: Any = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    payload = ErrorResponse(
        error=ErrorDetail(code=code, message=message, details=details)
    ).model_dump()
    return JSONResponse(status_code=status_code, content=payload, headers=headers)


def _merge_rate_limit_headers(
    request: Request, explicit_headers: dict[str, str] | None = None
) -> dict[str, str] | None:
    state_headers = getattr(request.state, "rate_limit_headers", None)
    if not state_headers and not explicit_headers:
        return None
    merged: dict[str, str] = {}
    if isinstance(state_headers, dict):
        merged.update({str(k): str(v) for k, v in state_headers.items()})
    if explicit_headers:
        merged.update(explicit_headers)
    return merged or None


def register_exception_handlers(app: FastAPI) -> None:
    """Attach global exception handlers producing the standard JSON error envelope."""

    @app.exception_handler(AppError)
    def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
        return _error_json_response(
            status_code=exc.status_code,
            code=exc.code,
            message=exc.message,
            details=exc.details,
            headers=_merge_rate_limit_headers(request, exc.headers),
        )

    @app.exception_handler(RequestValidationError)
    def handle_validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        serializable_errors = [
            {
                "loc": list(err.get("loc", ())),
                "msg": str(err.get("msg", "")),
                "type": str(err.get("type", "")),
            }
            for err in exc.errors()
        ]
        return _error_json_response(
            status_code=422,
            code="VALIDATION_ERROR",
            message="Request validation failed.",
            details=serializable_errors,
            headers=_merge_rate_limit_headers(request),
        )

    @app.exception_handler(StarletteHTTPException)
    def handle_http_exception(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        explicit = dict(exc.headers) if exc.headers else None
        return _error_json_response(
            status_code=exc.status_code,
            code=f"HTTP_{exc.status_code}",
            message=str(exc.detail),
            details=None,
            headers=_merge_rate_limit_headers(request, explicit),
        )

    @app.exception_handler(Exception)
    def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled error while processing %s %s", request.method, request.url.path)
        return _error_json_response(
            status_code=500,
            code="INTERNAL_ERROR",
            message="An internal server error occurred.",
            details=None,
        )
