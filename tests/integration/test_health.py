"""Baseline health and OpenAPI documentation tests (T-1, FR-10)."""

from fastapi.testclient import TestClient

from url_shortener.main import app


def test_health_baseline() -> None:
    """T-1 / FR-10: GET /health returns 200 OK JSON status."""
    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_docs_served() -> None:
    """T-1 / FR-10: Swagger UI is served at /docs."""
    with TestClient(app) as client:
        response = client.get("/docs")

    assert response.status_code == 200
