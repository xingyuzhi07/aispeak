import asyncio
import hashlib
import secrets
from uuid import UUID
from redis.asyncio import Redis

async def issue_ticket(redis: Redis, user_id: UUID, session_id: UUID) -> str:
    active = await redis.set(f"realtime_active:{user_id}", str(session_id), ex=60, nx=True)
    if not active:
        raise RuntimeError("REALTIME_CONCURRENT_LIMIT")
    ticket = secrets.token_urlsafe(32)
    digest = hashlib.sha256(ticket.encode()).hexdigest()
    created = await redis.set(f"ws_ticket:{digest}", f"{user_id}:{session_id}", ex=30, nx=True)
    if not created:
        await redis.delete(f"realtime_active:{user_id}")
        raise RuntimeError("Could not issue realtime ticket")
    return ticket

async def consume_ticket(redis: Redis, ticket: str, session_id: UUID) -> UUID | None:
    digest = hashlib.sha256(ticket.encode()).hexdigest()
    value = await redis.getdel(f"ws_ticket:{digest}")
    if not value:
        return None
    if isinstance(value, bytes):
        value = value.decode()
    ticket_user, ticket_session = value.split(":", 1)
    if ticket_session != str(session_id):
        await release_active(redis, UUID(ticket_user))
        return None
    return UUID(ticket_user)

async def release_active(redis: Redis, user_id: UUID) -> None:
    await redis.delete(f"realtime_active:{user_id}")

async def refresh_active(redis: Redis, user_id: UUID, session_id: UUID) -> None:
    while True:
        await redis.set(f"realtime_active:{user_id}", str(session_id), ex=60, xx=True)
        await asyncio.sleep(30)
