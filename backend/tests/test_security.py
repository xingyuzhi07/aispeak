from types import SimpleNamespace
from uuid import uuid4
import jwt
import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from app.core import security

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
