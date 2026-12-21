import asyncio
import selectors

from fastapi.testclient import TestClient

from app.main import app


def test_health_endpoint():
    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "healthy"
    assert data["application"] == "OYOON ALHAMRAN"


def test_database_health_endpoint():
    original_policy = asyncio.get_event_loop_policy()

    try:
        asyncio.set_event_loop_policy(
            asyncio.WindowsSelectorEventLoopPolicy()
        )

        with TestClient(app) as client:
            response = client.get("/health/database")

        assert response.status_code == 200

        data = response.json()

        assert data["status"] == "healthy"
        assert data["database"] == "connected"
        assert data["test"] == 1

    finally:
        asyncio.set_event_loop_policy(original_policy)