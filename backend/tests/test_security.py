import time
from types import SimpleNamespace
from uuid import uuid4
import jwt
import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from jwt.exceptions import PyJWKClientConnectionError, PyJWKSetError
from app.core import security

class FakeDb:
    def __init__(self, deleted=False):
        self.deleted = deleted

    async def fetchval(self, _query, _user_id):
        return self.deleted

    async def close(self):
        return None

def mock_db(monkeypatch, deleted=False):
    async def connect(_url):
        return FakeDb(deleted)
    monkeypatch.setattr(security.asyncpg, "connect", connect)

@pytest.mark.asyncio
async def test_missing_access_token_is_rejected() -> None:
    with pytest.raises(HTTPException) as error:
        await security.get_current_user(None)
    assert error.value.status_code == 401

@pytest.mark.asyncio
async def test_valid_jwt_returns_verified_user(monkeypatch) -> None:
    user_id = uuid4()
    monkeypatch.setattr(security.jwks_client, "get_signing_key_from_jwt", lambda token: SimpleNamespace(key="public-key"))
    monkeypatch.setattr(security.jwt, "decode", lambda *args, **kwargs: {"sub": str(user_id)})
    mock_db(monkeypatch)
    result = await security.get_current_user(HTTPAuthorizationCredentials(scheme="Bearer", credentials="token"))
    assert result.id == user_id
    assert result.access_token == "token"

@pytest.mark.asyncio
async def test_invalid_jwt_is_rejected(monkeypatch) -> None:
    monkeypatch.setattr(security.jwks_client, "get_signing_key_from_jwt", lambda token: SimpleNamespace(key="public-key"))
    def reject(*args, **kwargs):
        raise jwt.InvalidTokenError("invalid")
    monkeypatch.setattr(security.jwt, "decode", reject)
    with pytest.raises(HTTPException) as error:
        await security.get_current_user(HTTPAuthorizationCredentials(scheme="Bearer", credentials="bad-token"))
    assert error.value.status_code == 401

@pytest.mark.asyncio
async def test_deleted_account_jwt_is_rejected(monkeypatch) -> None:
    user_id = uuid4()
    monkeypatch.setattr(security.jwks_client, "get_signing_key_from_jwt", lambda token: SimpleNamespace(key="public-key"))
    monkeypatch.setattr(security.jwt, "decode", lambda *args, **kwargs: {"sub": str(user_id)})
    mock_db(monkeypatch, deleted=True)
    with pytest.raises(HTTPException) as error:
        await security.get_current_user(HTTPAuthorizationCredentials(scheme="Bearer", credentials="token"))
    assert error.value.status_code == 401

@pytest.mark.asyncio
async def test_jwks_connection_failure_returns_retryable_503_after_one_retry(monkeypatch) -> None:
    calls = {"count": 0}

    def unavailable(_token):
        calls["count"] += 1
        raise PyJWKClientConnectionError("upstream unavailable")

    monkeypatch.setattr(security.jwks_client, "get_signing_key_from_jwt", unavailable)
    monkeypatch.setattr(security, "JWKS_ATTEMPT_WAIT_SECONDS", 0)
    with pytest.raises(HTTPException) as error:
        await security.get_current_user(HTTPAuthorizationCredentials(scheme="Bearer", credentials="token"))
    assert calls["count"] == 2
    assert error.value.status_code == 503
    assert getattr(error.value, "code", None) == "AUTH_VERIFICATION_UNAVAILABLE"
    assert "稍后重试" in error.value.detail

@pytest.mark.asyncio
async def test_jwks_retry_recovers_after_one_connection_failure(monkeypatch) -> None:
    user_id = uuid4()
    calls = {"count": 0}

    def flaky(_token):
        calls["count"] += 1
        if calls["count"] == 1:
            raise PyJWKClientConnectionError("transient failure")
        return SimpleNamespace(key="public-key")

    monkeypatch.setattr(security.jwks_client, "get_signing_key_from_jwt", flaky)
    monkeypatch.setattr(security, "JWKS_ATTEMPT_WAIT_SECONDS", 0)
    monkeypatch.setattr(security.jwt, "decode", lambda *args, **kwargs: {"sub": str(user_id)})
    mock_db(monkeypatch)
    result = await security.get_current_user(HTTPAuthorizationCredentials(scheme="Bearer", credentials="token"))
    assert result.id == user_id
    assert calls["count"] == 2

@pytest.mark.asyncio
async def test_malformed_jwks_payload_returns_503_instead_of_401_or_500(monkeypatch) -> None:
    calls = {"count": 0}

    def malformed(_token):
        calls["count"] += 1
        raise PyJWKSetError("malformed upstream JWK set")

    monkeypatch.setattr(security.jwks_client, "get_signing_key_from_jwt", malformed)
    monkeypatch.setattr(security, "JWKS_ATTEMPT_WAIT_SECONDS", 0)
    with pytest.raises(HTTPException) as error:
        await security.get_current_user(HTTPAuthorizationCredentials(scheme="Bearer", credentials="token"))
    assert calls["count"] == 2
    assert error.value.status_code == 503
    assert getattr(error.value, "code", None) == "AUTH_VERIFICATION_UNAVAILABLE"

@pytest.mark.asyncio
async def test_jwks_hanging_fetch_times_out_fast_as_503(monkeypatch) -> None:
    def hang(_token):
        time.sleep(0.2)
        return SimpleNamespace(key="public-key")

    monkeypatch.setattr(security.jwks_client, "get_signing_key_from_jwt", hang)
    monkeypatch.setattr(security, "JWKS_STEP_TIMEOUT_SECONDS", 0.02)
    monkeypatch.setattr(security, "JWKS_ATTEMPT_WAIT_SECONDS", 0)
    started = time.monotonic()
    with pytest.raises(HTTPException) as error:
        await security.get_current_user(HTTPAuthorizationCredentials(scheme="Bearer", credentials="token"))
    assert time.monotonic() - started < 0.2
    assert error.value.status_code == 503
    assert getattr(error.value, "code", None) == "AUTH_VERIFICATION_UNAVAILABLE"
