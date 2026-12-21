import asyncio
import logging

from arq import ArqRedis

logger = logging.getLogger(__name__)
ENQUEUE_TIMEOUT_SECONDS = 3.0


async def enqueue_analysis_job(
    redis: ArqRedis,
    session_id: str,
    job_id: str,
    attempt_count: int,
    *,
    timeout_seconds: float = ENQUEUE_TIMEOUT_SECONDS,
) -> bool:
    """Best-effort enqueue after the analysis job row has been committed.

    The database job stays queued when Redis is temporarily unavailable; the
    worker's reconciler (and retry-analysis) picks it up once Redis is back.
    """
    try:
        await asyncio.wait_for(
            redis.enqueue_job("analyze_session", session_id, _job_id=f"{job_id}:attempt:{attempt_count + 1}"),
            timeout=timeout_seconds,
        )
        return True
    except Exception as exc:
        logger.warning("Analysis job enqueue deferred: type=%s", type(exc).__name__)
        return False
