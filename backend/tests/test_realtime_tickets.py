import asyncio
from uuid import uuid4
import pytest
from app.core.realtime_tickets import consume_ticket, issue_ticket, release_active, refresh_active

class FakeRedis:
    def __init__(self):
        self.values = {}
        self.expirations = {}
    async def set(self, key, value, ex=None, nx=False, xx=False):
        if nx and key in self.values:
            return False
        if xx and key not in self.values:
            return False
        self.values[key] = value
        self.expirations[key] = ex
        return True
    async def get(self, key):
        return self.values.get(key)
    async def getdel(self, key):
        return self.values.pop(key, None)
    async def delete(self, key):
        self.values.pop(key, None)

@pytest.mark.asyncio
async def test_ticket_is_single_use_and_bound_to_session() -> None:
    redis = FakeRedis()
    user_id = uuid4()
    session_id = uuid4()
    ticket = await issue_ticket(redis, user_id, session_id)
    consumed = await consume_ticket(redis, ticket, session_id)
    assert consumed is not None and consumed[0] == user_id and consumed[1]
    assert await consume_ticket(redis, ticket, session_id) is None

@pytest.mark.asyncio
async def test_second_realtime_connection_is_limited_and_released() -> None:
    redis = FakeRedis()
    user_id = uuid4()
    first = uuid4()
    second = uuid4()
    await issue_ticket(redis, user_id, first)
    with pytest.raises(RuntimeError, match="REALTIME_CONCURRENT_LIMIT"):
        await issue_ticket(redis, user_id, second)
    await release_active(redis, user_id)
    ticket = await issue_ticket(redis, user_id, second)
    assert await consume_ticket(redis, ticket, first) is None
    second_ticket = await issue_ticket(redis, user_id, second)
    assert (await consume_ticket(redis, second_ticket, second))[0] == user_id

@pytest.mark.asyncio
async def test_ticket_ttl_and_active_refresh(monkeypatch: pytest.MonkeyPatch) -> None:
    redis = FakeRedis()
    user_id = uuid4()
    session_id = uuid4()
    await issue_ticket(redis, user_id, session_id)
    assert redis.expirations[f"realtime_active:{user_id}"] == 60
    ticket_key = next(key for key in redis.expirations if key.startswith("ws_ticket:"))
    assert redis.expirations[ticket_key] == 30

    async def stop_after_one_refresh(_seconds: int):
        raise asyncio.CancelledError

    monkeypatch.setattr("app.core.realtime_tickets.asyncio.sleep", stop_after_one_refresh)
    with pytest.raises(asyncio.CancelledError):
        await refresh_active(redis, user_id, session_id)
    assert redis.expirations[f"realtime_active:{user_id}"] == 60

@pytest.mark.asyncio
async def test_wrong_session_consumption_releases_active_lock() -> None:
    redis = FakeRedis()
    user_id = uuid4()
    session_id = uuid4()
    ticket = await issue_ticket(redis, user_id, session_id)
    assert await consume_ticket(redis, ticket, uuid4()) is None
    assert f"realtime_active:{user_id}" not in redis.values


@pytest.mark.asyncio
async def test_same_session_reconnect_replaces_lease_and_old_release_is_ignored() -> None:
    redis = FakeRedis()
    user_id = uuid4()
    session_id = uuid4()
    first_ticket = await issue_ticket(redis, user_id, session_id)
    first_user, first_lease = await consume_ticket(redis, first_ticket, session_id)
    assert first_user == user_id and first_lease
    # Old connection still draining: a reconnect ticket for the same session must succeed.
    second_ticket = await issue_ticket(redis, user_id, session_id)
    second_user, second_lease = await consume_ticket(redis, second_ticket, session_id)
    assert second_user == user_id and second_lease and second_lease != first_lease
    await release_active(redis, user_id, session_id, first_lease)
    assert f"realtime_active:{user_id}" in redis.values
    await release_active(redis, user_id, session_id, second_lease)
    assert f"realtime_active:{user_id}" not in redis.values


@pytest.mark.asyncio
async def test_unused_reconnect_ticket_does_not_strand_active_lease() -> None:
    redis = FakeRedis()
    user_id = uuid4()
    session_id = uuid4()
    first_ticket = await issue_ticket(redis, user_id, session_id)
    _, first_lease = await consume_ticket(redis, first_ticket, session_id)
    # Issuing but never consuming a reconnect ticket must not replace the live lease.
    await issue_ticket(redis, user_id, session_id)
    await release_active(redis, user_id, session_id, first_lease)
    assert f"realtime_active:{user_id}" not in redis.values
