import pytest
from fastapi import HTTPException
from app.core.rate_limit import enforce_rate_limit

class FakeRedis:
    def __init__(self):
        self.values = {}
    async def incr(self, key):
        self.values[key] = self.values.get(key, 0) + 1
        return self.values[key]
    async def expire(self, key, seconds):
        return True

@pytest.mark.asyncio
async def test_rate_limit_allows_then_rejects_over_limit() -> None:
    redis = FakeRedis()
    user = "user-1"
    for _ in range(3):
        await enforce_rate_limit(redis, user, "test", limit=3)
    with pytest.raises(HTTPException) as error:
        await enforce_rate_limit(redis, user, "test", limit=3)
    assert error.value.status_code == 429

@pytest.mark.asyncio
async def test_rate_limit_is_scoped_per_user() -> None:
    redis = FakeRedis()
    await enforce_rate_limit(redis, "user-a", "test", limit=1)
    await enforce_rate_limit(redis, "user-b", "test", limit=1)
