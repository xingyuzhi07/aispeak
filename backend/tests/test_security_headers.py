from fastapi.testclient import TestClient
from uuid import uuid4
import logging
import pytest
from app.main import app, SensitiveLogFilter, settings
from app.core.config import Settings
from app.core.security import CurrentUser, get_current_user

client = TestClient(app)

def test_security_headers_are_present() -> None:
    response = client.get("/api/v1/health/live")
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert "frame-ancestors 'none'" in response.headers["content-security-policy"]
    assert "strict-transport-security" not in response.headers

def test_access_log_filter_redacts_realtime_ticket() -> None:
    record = logging.LogRecord("uvicorn.access", logging.INFO, __file__, 1, '%s - "%s %s HTTP/%s" %d', ("127.0.0.1", "GET", "/ws/realtime/session?ticket=test-ticket&token=test-token", "1.1", 101), None)
    SensitiveLogFilter().filter(record)
    rendered = record.getMessage()
    assert "test-ticket" not in rendered
    assert "test-token" not in rendered
    assert "ticket=[REDACTED]" in rendered
    assert "token=[REDACTED]" in rendered

def test_production_hsts_and_cors_controls(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "environment", "production")
    response = client.get("/api/v1/health/live")
    assert response.headers["strict-transport-security"] == "max-age=31536000; includeSubDomains"
    rejected = client.options("/api/v1/questions", headers={"Origin": "https://untrusted.example", "Access-Control-Request-Method": "GET"})
    assert rejected.status_code == 400
    assert "access-control-allow-origin" not in rejected.headers
    allowed_origin = settings.cors_origins[0]
    allowed = client.options("/api/v1/questions", headers={"Origin": allowed_origin, "Access-Control-Request-Method": "GET"})
    assert allowed.status_code == 200
    assert allowed.headers["access-control-allow-origin"] == allowed_origin

def test_production_settings_reject_local_cors() -> None:
    values = {
        "environment": "production", "supabase_url": "https://example.supabase.co",
        "supabase_publishable_key": "x", "supabase_secret_key": "x", "database_url": "postgresql://x",
        "moss_api_key": "x", "embedding_api_key": "x", "embedding_base_url": "https://example.com",
    }
    with pytest.raises(ValueError, match="must not include localhost"):
        Settings(**values)
    settings_value = Settings(**values, cors_origins=["https://app.example.com"])
    assert settings_value.cors_origins == ["https://app.example.com"]

def test_validation_errors_use_problem_json_without_leaking_input() -> None:
    user = CurrentUser(id=uuid4(), access_token="test")
    app.dependency_overrides[get_current_user] = lambda: user
    try:
        response = client.post("/api/v1/sessions", headers={"Idempotency-Key": "valid-key-123"}, json={"question_id": "bad-uuid", "mode": "invalid"})
    finally:
        app.dependency_overrides.pop(get_current_user, None)
    assert response.status_code == 422
    assert response.headers["content-type"] == "application/problem+json"
    payload = response.json()
    assert payload["code"] == "VALIDATION_ERROR"
    assert payload["status"] == 422
    assert payload["request_id"].startswith("req_")
    assert payload["retryable"] is False
    assert "bad-uuid" not in response.text
