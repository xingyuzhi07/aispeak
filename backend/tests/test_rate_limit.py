import asyncio
import time
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

import app.core.rate_limit as rate_limit_module
from app.core.rate_limit import enforce_rate_limit, enforce_rate_limit_or_degrade

class FakeRedis:
    def __init__(self):
        self.values = {}
    async def incr(self, key):
        self.values[key] = self.values.get(key, 0) + 1
        return self.values[key]
    async def expire(self, key, seconds):
        return True

class FailingRedis:
    async def incr(self, key):
        raise ConnectionError("redis unavailable")
    async def expire(self, key, seconds):
        return True

class SlowRedis:
    async def incr(self, key):
        await asyncio.sleep(0.5)
        return 1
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

@pytest.mark.asyncio
async def test_rate_limit_degrades_in_development_when_redis_is_unavailable() -> None:
    assert await enforce_rate_limit_or_degrade(FailingRedis(), "user-1", "sessions", production=False) is False

@pytest.mark.asyncio
async def test_rate_limit_degrades_in_development_when_redis_is_missing() -> None:
    assert await enforce_rate_limit_or_degrade(None, "user-1", "sessions", production=False) is False

@pytest.mark.asyncio
async def test_rate_limit_fails_closed_with_problem_code_in_production() -> None:
    with pytest.raises(HTTPException) as error:
        await enforce_rate_limit_or_degrade(FailingRedis(), "user-1", "sessions", production=True)
    assert error.value.status_code == 503
    assert getattr(error.value, "code", None) == "RATE_LIMIT_UNAVAILABLE"
    assert error.value.detail == "服务暂时不可用，请稍后重试。"

@pytest.mark.asyncio
async def test_rate_limit_reads_production_mode_from_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(rate_limit_module, "get_settings", lambda: SimpleNamespace(environment="production"))
    with pytest.raises(HTTPException) as error:
        await enforce_rate_limit_or_degrade(None, "user-1", "sessions")
    assert error.value.status_code == 503

@pytest.mark.asyncio
async def test_rate_limit_times_out_quickly_and_degrades_in_development() -> None:
    started = time.monotonic()
    assert await enforce_rate_limit_or_degrade(SlowRedis(), "user-1", "sessions", timeout_seconds=0.02, production=False) is False
    assert time.monotonic() - started < 0.3

@pytest.mark.asyncio
async def test_rate_limit_timeout_fails_closed_in_production() -> None:
    started = time.monotonic()
    with pytest.raises(HTTPException) as error:
        await enforce_rate_limit_or_degrade(SlowRedis(), "user-1", "sessions", timeout_seconds=0.02, production=True)
    assert time.monotonic() - started < 0.3
    assert error.value.status_code == 503

@pytest.mark.asyncio
async def test_rate_limit_overflow_still_raises_429_in_production() -> None:
    redis = FakeRedis()
    await enforce_rate_limit_or_degrade(redis, "user-1", "sessions", limit=1, production=True)
    with pytest.raises(HTTPException) as error:
        await enforce_rate_limit_or_degrade(redis, "user-1", "sessions", limit=1, production=True)
    assert error.value.status_code == 429
