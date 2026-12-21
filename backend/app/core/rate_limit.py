import asyncio
import logging

from fastapi import HTTPException
from redis.asyncio import Redis

from app.core.config import get_settings
from app.core.problems import api_problem

logger = logging.getLogger(__name__)
RATE_LIMIT_TIMEOUT_SECONDS = 1.5


async def enforce_rate_limit(redis: Redis, user_id: str, scope: str, limit: int = 30, window_seconds: int = 60) -> None:
    key = f"rate:{scope}:{user_id}"
    count = await redis.incr(key)
    if count == 1:
        await redis.expire(key, window_seconds)
    if count > limit:
        raise HTTPException(429, "Rate limit exceeded")


async def enforce_rate_limit_or_degrade(
    redis: Redis | None,
    user_id: str,
    scope: str,
    *,
    limit: int = 30,
    window_seconds: int = 60,
    timeout_seconds: float = RATE_LIMIT_TIMEOUT_SECONDS,
    production: bool | None = None,
    unavailable_detail: str = "服务暂时不可用，请稍后重试。",
) -> bool:
    """Count one request, failing open in development when Redis is unavailable.

    Production keeps the rate limit closed with a retryable 503 problem instead of
    surfacing a raw Redis exception as HTTP 500.
    """
    if production is None:
        production = get_settings().environment == "production"
    if redis is None:
        if production:
            raise api_problem(503, "RATE_LIMIT_UNAVAILABLE", unavailable_detail)
        logger.warning("Rate limiter unavailable: scope=%s type=missing", scope)
        return False
    try:
        await asyncio.wait_for(
            enforce_rate_limit(redis, user_id, scope, limit=limit, window_seconds=window_seconds),
            timeout=timeout_seconds,
        )
        return True
    except HTTPException:
        raise
    except Exception as exc:
        logger.warning("Rate limiter unavailable: scope=%s type=%s", scope, type(exc).__name__)
        if production:
            raise api_problem(503, "RATE_LIMIT_UNAVAILABLE", unavailable_detail) from None
        return False
