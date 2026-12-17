import asyncio
from dataclasses import dataclass
from typing import Annotated
from uuid import UUID
import asyncpg
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import PyJWKClient
from app.core.config import get_settings

settings = get_settings()
jwks_client = PyJWKClient(settings.supabase_jwks_url, cache_keys=True, lifespan=300)
bearer = HTTPBearer(auto_error=False)

@dataclass(frozen=True)
class CurrentUser:
    id: UUID
    access_token: str

async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> CurrentUser:
    if credentials is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Missing access token")
    token = credentials.credentials
    try:
        signing_key = await asyncio.to_thread(jwks_client.get_signing_key_from_jwt, token)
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
    except (jwt.InvalidTokenError, KeyError, ValueError):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid access token") from None

CurrentUserDep = Annotated[CurrentUser, Depends(get_current_user)]
