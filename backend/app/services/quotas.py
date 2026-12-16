from fastapi import HTTPException

ANALYSIS_FREE_PER_MONTH = 3
REALTIME_FREE_MS_PER_MONTH = 2 * 5 * 60 * 1000

async def assert_analysis_quota(db, user_id) -> None:
    used = await db.fetchval("select count(distinct session_id) from public.usage_events where user_id=$1 and provider='deepseek' and event_type='analysis' and created_at >= date_trunc('month', now())", user_id)
    if used >= ANALYSIS_FREE_PER_MONTH:
        raise HTTPException(429, "Monthly analysis quota exceeded")

async def assert_realtime_quota(db, user_id) -> None:
    used = await db.fetchval("select coalesce(sum(quantity), 0) from public.usage_events where user_id=$1 and provider='moss' and event_type='realtime' and created_at >= date_trunc('month', now())", user_id)
    if used >= REALTIME_FREE_MS_PER_MONTH:
        raise HTTPException(429, "Monthly realtime quota exceeded")
