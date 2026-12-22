from collections.abc import AsyncIterator
import asyncio
import hashlib
import hmac
import logging
from typing import Any

import asyncpg
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

from app.core.config import get_settings
from app.core.problems import api_problem
from app.core.rate_limit import enforce_rate_limit
from app.core.supabase import get_admin_supabase
from app.services.email_verification import (
    EmailVerificationService,
    VerificationMailer,
    build_mailer,
    code_pepper,
)

logger = logging.getLogger(__name__)
AUTH_RATE_LIMIT_TIMEOUT_SECONDS = 1.5
router = APIRouter(prefix="/auth", tags=["auth"])


class RegisterRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=6, max_length=72)
    nickname: str | None = Field(default=None, max_length=40)


class ResendVerificationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: str = Field(min_length=3, max_length=254)


class VerifyEmailRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: str = Field(min_length=3, max_length=254)
    code: str = Field(min_length=1, max_length=12)


class PasswordResetRequestBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: str = Field(min_length=3, max_length=254)


class PasswordResetConfirmRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: str = Field(min_length=3, max_length=254)
    code: str = Field(min_length=1, max_length=12)
    new_password: str = Field(min_length=6, max_length=72)


class AuthDb:
    """Lazy auth database handle that can release its connection during slow SMTP I/O."""

    def __init__(self) -> None:
        self._connection: asyncpg.Connection | None = None

    async def acquire(self) -> asyncpg.Connection:
        if self._connection is None:
            self._connection = await asyncpg.connect(get_settings().database_url)
        return self._connection

    async def release(self) -> None:
        connection, self._connection = self._connection, None
        if connection is not None:
            await connection.close()

    async def close(self) -> None:
        await self.release()

    async def fetchrow(self, query: str, *args):
        return await (await self.acquire()).fetchrow(query, *args)

    async def fetchval(self, query: str, *args):
        return await (await self.acquire()).fetchval(query, *args)

    async def fetch(self, query: str, *args):
        return await (await self.acquire()).fetch(query, *args)

    async def execute(self, query: str, *args):
        return await (await self.acquire()).execute(query, *args)

    def transaction(self):
        connection = self._connection
        if connection is None:
            raise RuntimeError("AuthDb connection is not acquired")
        return connection.transaction()


async def get_auth_db() -> AsyncIterator[AuthDb]:
    db = AuthDb()
    try:
        yield db
    finally:
        await db.close()


def get_auth_admin() -> Any:
    return get_admin_supabase()


def get_verification_mailer() -> VerificationMailer | None:
    return build_mailer(get_settings())


def service(
    db: AuthDb = Depends(get_auth_db),
    admin: Any = Depends(get_auth_admin),
    mailer: VerificationMailer | None = Depends(get_verification_mailer),
) -> EmailVerificationService:
    return EmailVerificationService(db=db, admin=admin, mailer=mailer, settings=get_settings())


def _rate_limit_identity(request: Request) -> str:
    settings = get_settings()
    host = ""
    if settings.trust_proxy_headers:
        forwarded = request.headers.get("x-forwarded-for", "")
        host = forwarded.split(",")[0].strip()
    if not host:
        host = request.client.host if request.client else "unknown"
    return hmac.new(code_pepper(settings), f"auth-ip:{host}".encode("utf-8"), hashlib.sha256).hexdigest()[:32]


async def enforce_auth_ip_limit(request: Request, scope: str, limit: int, window_seconds: int) -> None:
    settings = get_settings()
    redis = getattr(request.app.state, "redis", None)
    production = settings.environment == "production"
    if redis is None:
        if production:
            raise api_problem(503, "RATE_LIMIT_UNAVAILABLE", "认证服务暂时不可用，请稍后重试。")
        return
    try:
        await asyncio.wait_for(
            enforce_rate_limit(redis, _rate_limit_identity(request), f"auth-{scope}", limit=limit, window_seconds=window_seconds),
            timeout=AUTH_RATE_LIMIT_TIMEOUT_SECONDS,
        )
    except HTTPException:
        raise
    except Exception as exc:
        logger.warning("Auth rate limiter unavailable: type=%s", type(exc).__name__)
        if production:
            raise api_problem(503, "RATE_LIMIT_UNAVAILABLE", "认证服务暂时不可用，请稍后重试。") from None


async def register_rate_limit(request: Request) -> None:
    await enforce_auth_ip_limit(request, "register", 10, 600)


async def resend_rate_limit(request: Request) -> None:
    await enforce_auth_ip_limit(request, "resend", 15, 600)


async def verify_rate_limit(request: Request) -> None:
    await enforce_auth_ip_limit(request, "verify", 40, 600)


async def reset_request_rate_limit(request: Request) -> None:
    await enforce_auth_ip_limit(request, "reset-request", 10, 600)


async def reset_confirm_rate_limit(request: Request) -> None:
    await enforce_auth_ip_limit(request, "reset-confirm", 20, 600)


@router.post("/register", status_code=202, response_model=None, dependencies=[Depends(register_rate_limit)])
async def register(payload: RegisterRequest, verification: EmailVerificationService = Depends(service)) -> dict:
    return await verification.register(email=payload.email, password=payload.password, nickname=payload.nickname)


@router.post("/resend-verification", status_code=202, response_model=None, dependencies=[Depends(resend_rate_limit)])
async def resend_verification(payload: ResendVerificationRequest, verification: EmailVerificationService = Depends(service)) -> dict:
    return await verification.resend(email=payload.email)


@router.post("/verify-email", response_model=None, dependencies=[Depends(verify_rate_limit)])
async def verify_email(payload: VerifyEmailRequest, verification: EmailVerificationService = Depends(service)) -> dict:
    return await verification.verify(email=payload.email, code=payload.code)


@router.post("/password-reset/request", status_code=202, response_model=None, dependencies=[Depends(reset_request_rate_limit)])
async def request_password_reset(payload: PasswordResetRequestBody, verification: EmailVerificationService = Depends(service)) -> dict:
    return await verification.request_password_reset(email=payload.email)


@router.post("/password-reset/confirm", response_model=None, dependencies=[Depends(reset_confirm_rate_limit)])
async def confirm_password_reset(payload: PasswordResetConfirmRequest, verification: EmailVerificationService = Depends(service)) -> dict:
    return await verification.reset_password(email=payload.email, code=payload.code, new_password=payload.new_password)
