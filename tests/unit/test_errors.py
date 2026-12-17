"""Unit tests for the standard JSON error envelope and exception handlers (T-1)."""

from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel

from url_shortener.core.errors import AppError, register_exception_handlers


class _Payload(BaseModel):
    count: int


def _build_test_app() -> FastAPI:
    app = FastAPI()
    register_exception_handlers(app)

    @app.get("/app-error")
    def raise_app_error() -> None:
        raise AppError(
            status_code=429,
            code="RATE_LIMIT_EXCEEDED",
            message="Too many requests.",
            details={"limit": 10},
            headers={"Retry-After": "42", "X-RateLimit-Remaining": "0"},
        )

    @app.post("/validate")
    def validate_payload(body: _Payload) -> dict[str, int]:
        return {"count": body.count}

    @app.get("/boom")
    def raise_unhandled() -> None:
        raise RuntimeError("secret-db-password-must-not-leak")

    return app


def test_app_error_returns_standard_envelope_and_headers() -> None:
    """T-1: AppError serializes to the standard envelope and forwards custom headers."""
    client = TestClient(_build_test_app())

    response = client.get("/app-error")

    assert response.status_code == 429
    assert response.headers["Retry-After"] == "42"
    assert response.headers["X-RateLimit-Remaining"] == "0"
    assert response.json() == {
        "error": {
            "code": "RATE_LIMIT_EXCEEDED",
            "message": "Too many requests.",
            "details": {"limit": 10},
        }
    }


def test_validation_error_returns_standard_envelope() -> None:
    """T-1: FastAPI RequestValidationError returns 422 VALIDATION_ERROR envelope."""
    client = TestClient(_build_test_app())

    response = client.post("/validate", json={"count": "not-an-int"})

    assert response.status_code == 422
    body = response.json()
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert isinstance(body["error"]["message"], str)
    assert isinstance(body["error"]["details"], list)
    assert len(body["error"]["details"]) >= 1


def test_unhandled_exception_returns_500_without_leaking_details() -> None:
    """T-1: Unhandled exceptions return 500 INTERNAL_ERROR and never leak internal errors."""
    client = TestClient(_build_test_app(), raise_server_exceptions=False)

    response = client.get("/boom")

    assert response.status_code == 500
    body = response.json()
    assert body == {
        "error": {
            "code": "INTERNAL_ERROR",
            "message": "An internal server error occurred.",
            "details": None,
        }
    }
    assert "secret-db-password-must-not-leak" not in response.text
