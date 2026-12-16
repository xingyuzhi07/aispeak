from fastapi import HTTPException
from redis.asyncio import Redis

async def enforce_rate_limit(redis: Redis, user_id: str, scope: str, limit: int = 30, window_seconds: int = 60) -> None:
    key = f"rate:{scope}:{user_id}"
    count = await redis.incr(key)
    if count == 1:
        await redis.expire(key, window_seconds)
    if count > limit:
        raise HTTPException(429, "Rate limit exceeded")
