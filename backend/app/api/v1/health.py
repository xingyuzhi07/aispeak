import asyncpg
from fastapi import APIRouter, HTTPException
from redis.asyncio import Redis
from app.core.config import get_settings

router = APIRouter(prefix="/health", tags=["health"])

@router.get("/live")
async def live() -> dict[str, str]:
    return {"status": "ok"}

async def check_database() -> None:
    connection = await asyncpg.connect(get_settings().database_url, timeout=5)
    try:
        await connection.fetchval("select 1")
    finally:
        await connection.close()

async def check_redis() -> None:
    client = Redis.from_url(get_settings().redis_url, socket_connect_timeout=3)
    try:
        await client.ping()
    finally:
        await client.aclose()

@router.get("/ready", response_model=None)
async def ready() -> dict[str, str]:
    try:
        await check_database()
        await check_redis()
    except Exception as exc:
        raise HTTPException(503, f"Dependencies not ready: {type(exc).__name__}") from None
    return {"status": "ok", "database": "ready", "redis": "ready"}
