from fastapi import HTTPException
from app.core.config import get_settings

ANALYSIS_FREE_PER_MONTH = 3
REALTIME_FREE_MS_PER_MONTH = 2 * 5 * 60 * 1000

async def daily_analysis_usage(db) -> int:
    value = await db.fetchval("select count(distinct session_id) from public.usage_events where provider='deepseek' and event_type='analysis' and created_at >= date_trunc('day', now())")
    return int(value or 0)

async def daily_realtime_usage_ms(db) -> int:
    value = await db.fetchval("select coalesce(sum(quantity), 0) from public.usage_events where provider='moss' and event_type='realtime' and created_at >= date_trunc('day', now())")
    return int(value or 0)

def analysis_daily_limit_reached(used_today: int) -> bool:
    limit = get_settings().daily_analysis_limit
    return limit > 0 and used_today >= limit

def realtime_daily_limit_reached(used_today_ms: int) -> bool:
    limit = get_settings().daily_realtime_ms_limit
    return limit > 0 and used_today_ms >= limit

async def assert_analysis_quota(db, user_id) -> None:
    used = await db.fetchval("select count(distinct session_id) from public.usage_events where user_id=$1 and provider='deepseek' and event_type='analysis' and created_at >= date_trunc('month', now())", user_id)
    if used >= ANALYSIS_FREE_PER_MONTH:
        raise HTTPException(429, "Monthly analysis quota exceeded")
    if analysis_daily_limit_reached(await daily_analysis_usage(db)):
        raise HTTPException(429, "Daily analysis capacity reached. Please try again tomorrow.")

async def assert_realtime_quota(db, user_id) -> None:
    used = await db.fetchval("select coalesce(sum(quantity), 0) from public.usage_events where user_id=$1 and provider='moss' and event_type='realtime' and created_at >= date_trunc('month', now())", user_id)
    if used >= REALTIME_FREE_MS_PER_MONTH:
        raise HTTPException(429, "Monthly realtime quota exceeded")
    if realtime_daily_limit_reached(await daily_realtime_usage_ms(db)):
        raise HTTPException(429, "Daily realtime capacity reached. Please try again tomorrow.")
