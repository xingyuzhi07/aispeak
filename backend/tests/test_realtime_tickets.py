from uuid import uuid4
import pytest
from app.core.realtime_tickets import consume_ticket, issue_ticket, release_active

class FakeRedis:
    def __init__(self):
        self.values = {}
    async def set(self, key, value, ex=None, nx=False, xx=False):
        if nx and key in self.values:
            return False
        if xx and key not in self.values:
            return False
        self.values[key] = value
        return True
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
    assert await consume_ticket(redis, ticket, session_id) == user_id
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
    assert await consume_ticket(redis, second_ticket, second) == user_id
