import pytest
from fastapi import HTTPException
from app.services.quotas import ANALYSIS_FREE_PER_MONTH, REALTIME_FREE_MS_PER_MONTH, assert_analysis_quota, assert_realtime_quota

class FakeDb:
    def __init__(self, value):
        self.value = value
    async def fetchval(self, sql, user_id):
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
