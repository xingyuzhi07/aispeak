import pytest
from fastapi import HTTPException
from app.services.quotas import ANALYSIS_FREE_PER_MONTH, REALTIME_FREE_MS_PER_MONTH, assert_analysis_quota, assert_realtime_quota

class FakeDb:
    def __init__(self, value, daily=0):
        self.value = value
        self.daily = daily
    async def fetchval(self, sql, *args):
        if len(args) == 0:
            return self.daily
        return self.value

@pytest.mark.asyncio
async def test_analysis_quota_boundaries() -> None:
    await assert_analysis_quota(FakeDb(ANALYSIS_FREE_PER_MONTH - 1), "user")
    with pytest.raises(HTTPException) as error:
        await assert_analysis_quota(FakeDb(ANALYSIS_FREE_PER_MONTH), "user")
    assert error.value.status_code == 429

@pytest.mark.asyncio
async def test_realtime_quota_boundaries() -> None:
    await assert_realtime_quota(FakeDb(REALTIME_FREE_MS_PER_MONTH - 1), "user")
    with pytest.raises(HTTPException) as error:
        await assert_realtime_quota(FakeDb(REALTIME_FREE_MS_PER_MONTH), "user")
    assert error.value.status_code == 429


@pytest.mark.asyncio
async def test_daily_hard_stop_blocks_new_analysis_and_realtime(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.core.config import get_settings
    settings = get_settings()
    monkeypatch.setattr(settings, "daily_analysis_limit", 5)
    monkeypatch.setattr(settings, "daily_realtime_ms_limit", 60000)
    with pytest.raises(HTTPException) as analysis_error:
        await assert_analysis_quota(FakeDb(0, daily=5), "user")
    assert analysis_error.value.status_code == 429
    assert "Daily analysis" in analysis_error.value.detail
    with pytest.raises(HTTPException) as realtime_error:
        await assert_realtime_quota(FakeDb(0, daily=60000), "user")
    assert realtime_error.value.status_code == 429
    assert "Daily realtime" in realtime_error.value.detail
