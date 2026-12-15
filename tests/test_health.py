from fastapi.testclient import TestClient
from src.url_shortener.main import app

client = TestClient(app)

def test_docs():
    response = client.get("/docs")

    assert response.status_code == 200