"""Deep health check and OpenAPI documentation integration tests (T-1, T-14, FR-10, NFR-4)."""

from fastapi import FastAPI
from fastapi.testclient import TestClient
from redis.exceptions import ConnectionError as RedisConnectionError
from sqlalchemy.exc import OperationalError

from url_shortener.db.session import create_session_factory
from url_shortener.main import app


class _FailingHealthRedisClient:
    def ping(self) -> bool:
        raise RedisConnectionError("Simulated Redis outage on PING")

    def close(self) -> None:
        return None


class _FailingHealthSession:
    def execute(self, *_args: object, **_kwargs: object) -> object:
        raise OperationalError("SELECT 1", None, RuntimeError("Simulated Postgres outage"))

    def close(self) -> None:
        return None


def _failing_session_factory() -> _FailingHealthSession:
    return _FailingHealthSession()


def test_health_baseline() -> None:
    """T-1, T-14 / FR-10 AC-10.1: GET /health returns 200 OK with Postgres + Redis checks."""
    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "checks": {"postgres": "up", "redis": "up"},
    }


def test_docs_served() -> None:
    """T-1 / FR-10: Swagger UI is served at /docs."""
    with TestClient(app) as client:
        response = client.get("/docs")

    assert response.status_code == 200


def test_health_degraded_when_redis_down(client: TestClient, app_with_state: FastAPI) -> None:
    """T-14 / FR-10 AC-10.2, NFR-4: Postgres up + Redis down returns 200 degraded."""
    app_with_state.state.redis_client = _FailingHealthRedisClient()

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "degraded",
        "checks": {"postgres": "up", "redis": "down"},
    }


def test_health_unhealthy_503_when_postgres_down(
    client: TestClient, app_with_state: FastAPI
) -> None:
    """T-14 / FR-10 AC-10.3: Postgres down returns 503 unhealthy regardless of Redis state."""
    original_factory = app_with_state.state.session_factory
    try:
        app_with_state.state.session_factory = _failing_session_factory

        pg_down_redis_up = client.get("/health")
        assert pg_down_redis_up.status_code == 503
        assert pg_down_redis_up.json() == {
            "status": "unhealthy",
            "checks": {"postgres": "down", "redis": "up"},
        }

        app_with_state.state.redis_client = _FailingHealthRedisClient()
        both_down = client.get("/health")
        assert both_down.status_code == 503
        assert both_down.json() == {
            "status": "unhealthy",
            "checks": {"postgres": "down", "redis": "down"},
        }
    finally:
        if original_factory is None:
            app_with_state.state.session_factory = create_session_factory(
                app_with_state.state.db_engine
            )
        else:
            app_with_state.state.session_factory = original_factory


def test_openapi_declares_routes_error_models_and_api_key_security(client: TestClient) -> None:
    """T-14 / FR-10 AC-10.4: OpenAPI schema exposes X-API-Key security and active routes."""
    response = client.get("/openapi.json")
    assert response.status_code == 200

    schema = response.json()
    schemes = schema.get("components", {}).get("securitySchemes", {})
    assert schemes["APIKeyHeader"] == {
        "type": "apiKey",
        "in": "header",
        "name": "X-API-Key",
    }

    paths = schema.get("paths", {})
    assert "post" in paths["/api/links"]
    assert "get" in paths["/api/links/{code}"]
    assert "delete" in paths["/api/links/{code}"]
    assert "get" in paths["/{code}"]
    assert "get" in paths["/health"]
    assert "get" in paths["/"]
    assert "ErrorResponse" in schema.get("components", {}).get("schemas", {})
    assert "HealthResponse" in schema.get("components", {}).get("schemas", {})
