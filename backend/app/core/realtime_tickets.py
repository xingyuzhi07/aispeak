import asyncio
import hashlib
import secrets
from uuid import UUID
from redis.asyncio import Redis


def _decode(value) -> str:
    return value.decode() if isinstance(value, bytes) else str(value)


def _active_value(session_id: UUID, lease: str) -> str:
    return f"{session_id}:{lease}"


def _active_key(user_id: UUID) -> str:
    return f"realtime_active:{user_id}"


async def issue_ticket(redis: Redis, user_id: UUID, session_id: UUID) -> str:
    """Issue a single-use ticket and reserve the user's active realtime slot.

    A reconnect for the same session must be allowed while the previous socket is
    still tearing down (its event queue may take seconds to drain). The new lease
    is applied when the ticket is consumed, so an unused reconnect ticket never
    steals or strands the live connection's reservation. Different sessions still
    hit the per-user concurrency limit with HTTP 429.
    """
    key = _active_key(user_id)
    lease = secrets.token_hex(8)
    active = await redis.set(key, _active_value(session_id, lease), ex=60, nx=True)
    if not active:
        existing = await redis.get(key)
        existing_value = _decode(existing) if existing is not None else ""
        existing_session = existing_value.split(":", 1)[0]
        if existing is None:
            # The previous reservation expired between SET NX and GET; claim it for this connection.
            active = await redis.set(key, _active_value(session_id, lease), ex=60, nx=True)
            if not active:
                raise RuntimeError("REALTIME_CONCURRENT_LIMIT")
        elif existing_session != str(session_id):
            raise RuntimeError("REALTIME_CONCURRENT_LIMIT")
    ticket = secrets.token_urlsafe(32)
    digest = hashlib.sha256(ticket.encode()).hexdigest()
    created = await redis.set(f"ws_ticket:{digest}", f"{user_id}:{session_id}:{lease}", ex=30, nx=True)
    if not created:
        if active:
            await release_active(redis, user_id, session_id, lease)
        raise RuntimeError("Could not issue realtime ticket")
    return ticket


async def consume_ticket(redis: Redis, ticket: str, session_id: UUID) -> tuple[UUID, str | None] | None:
    digest = hashlib.sha256(ticket.encode()).hexdigest()
    value = await redis.getdel(f"ws_ticket:{digest}")
    if not value:
        return None
    parts = _decode(value).split(":")
    if len(parts) < 2:
        return None
    ticket_user, ticket_session = parts[0], parts[1]
    lease = parts[2] if len(parts) > 2 else None
    if ticket_session != str(session_id):
        await release_active(redis, UUID(ticket_user), UUID(ticket_session), lease)
        return None
    if lease is not None:
        await redis.set(_active_key(UUID(ticket_user)), _active_value(UUID(ticket_session), lease), ex=60)
    return UUID(ticket_user), lease


async def release_active(redis: Redis, user_id: UUID, session_id: UUID | None = None, lease: str | None = None) -> None:
    key = _active_key(user_id)
    if session_id is None or lease is None:
        await redis.delete(key)
        return
    existing = await redis.get(key)
    if existing is not None and _decode(existing) == _active_value(session_id, lease):
        await redis.delete(key)


async def refresh_active(redis: Redis, user_id: UUID, session_id: UUID, lease: str | None = None) -> None:
    key = _active_key(user_id)
    expected = _active_value(session_id, lease) if lease is not None else None
    while True:
        if expected is not None:
            existing = await redis.get(key)
            if existing is None or _decode(existing) != expected:
                return
            await redis.set(key, expected, ex=60, xx=True)
        else:
            await redis.set(key, str(session_id), ex=60, xx=True)
        await asyncio.sleep(30)
