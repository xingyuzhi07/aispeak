from fastapi.testclient import TestClient
import logging
from app.main import app, SensitiveLogFilter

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
