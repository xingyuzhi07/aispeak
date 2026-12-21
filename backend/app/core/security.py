import asyncio
import json
import logging
from dataclasses import dataclass
from typing import Annotated
from uuid import UUID
import asyncpg
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import PyJWKClient
from jwt.exceptions import PyJWKClientConnectionError, PyJWKClientError, PyJWKSetError
from app.core.config import get_settings
from app.core.problems import api_problem

logger = logging.getLogger(__name__)
settings = get_settings()
JWKS_TIMEOUT_SECONDS = 4.0
JWKS_STEP_TIMEOUT_SECONDS = 5.0
JWKS_FETCH_ATTEMPTS = 2
JWKS_ATTEMPT_WAIT_SECONDS = 0.25
JWKS_UNAVAILABLE_ERRORS = (PyJWKClientConnectionError, PyJWKSetError, json.JSONDecodeError, TimeoutError)
jwks_client = PyJWKClient(settings.supabase_jwks_url, cache_keys=True, lifespan=300, timeout=JWKS_TIMEOUT_SECONDS)
bearer = HTTPBearer(auto_error=False)

@dataclass(frozen=True)
class CurrentUser:
    id: UUID
    access_token: str


async def _get_signing_key(token: str):
    last_error: Exception | None = None
    for attempt in range(JWKS_FETCH_ATTEMPTS):
        try:
            return await asyncio.wait_for(
                asyncio.to_thread(jwks_client.get_signing_key_from_jwt, token),
                timeout=JWKS_STEP_TIMEOUT_SECONDS,
            )
        except JWKS_UNAVAILABLE_ERRORS as exc:
            last_error = exc
            if attempt + 1 < JWKS_FETCH_ATTEMPTS:
                await asyncio.sleep(JWKS_ATTEMPT_WAIT_SECONDS)
    assert last_error is not None
    raise last_error


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> CurrentUser:
    if credentials is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Missing access token")
    token = credentials.credentials
    try:
        signing_key = await _get_signing_key(token)
        claims = jwt.decode(
            token,
            signing_key.key,
            algorithms=["ES256", "RS256"],
            audience="authenticated",
            issuer=settings.supabase_issuer,
            options={"require": ["exp", "iat", "sub", "iss"]},
        )
        user_id = UUID(claims["sub"])
        db = await asyncpg.connect(settings.database_url)
        try:
            deleted = await db.fetchval("select 1 from public.admin_audit_logs where target_id=$1 and action='account_deletion_requested' and detail->>'status'='deleted' limit 1", str(user_id))
        finally:
            await db.close()
        if deleted:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Account has been deleted") from None
        return CurrentUser(id=user_id, access_token=token)
    except JWKS_UNAVAILABLE_ERRORS as exc:
        logger.warning("JWKS fetch unavailable: type=%s", type(exc).__name__)
        raise api_problem(503, "AUTH_VERIFICATION_UNAVAILABLE", "登录校验服务暂时不可用，请稍后重试。") from None
    except (jwt.InvalidTokenError, PyJWKClientError, KeyError, ValueError):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid access token") from None

CurrentUserDep = Annotated[CurrentUser, Depends(get_current_user)]
