from unittest.mock import AsyncMock
from fastapi.testclient import TestClient
from app.api.v1 import health
from app.main import app

client = TestClient(app)

def test_live_does_not_call_external_services() -> None:
    response = client.get("/api/v1/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_ready_checks_database_and_redis(monkeypatch) -> None:
    database = AsyncMock()
    redis = AsyncMock()
    monkeypatch.setattr(health, "check_database", database)
    monkeypatch.setattr(health, "check_redis", redis)
    response = client.get("/api/v1/health/ready")
    assert response.status_code == 200
    assert response.json()["database"] == "ready"
    database.assert_awaited_once()
    redis.assert_awaited_once()

def test_ready_returns_problem_json_on_dependency_failure(monkeypatch) -> None:
    monkeypatch.setattr(health, "check_database", AsyncMock(side_effect=TimeoutError()))
    response = client.get("/api/v1/health/ready")
    assert response.status_code == 503
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.json()["code"] == "UPSTREAM_UNAVAILABLE"
    assert response.json()["retryable"] is True
