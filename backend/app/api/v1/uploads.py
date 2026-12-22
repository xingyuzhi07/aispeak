import asyncio
import hashlib
import json
from typing import Annotated
from uuid import UUID
import asyncpg
from arq import ArqRedis
from fastapi import APIRouter, Header, HTTPException
from fastapi.responses import JSONResponse
from app.core.config import get_settings
from app.core.jobs import enqueue_analysis_job
from app.core.supabase import get_admin_supabase
from app.models.practice import TextAnswerCreate, UploadGrantCreate
from app.core.security import CurrentUserDep
from app.services.scoring import objective_metrics
from app.services.storage import extension_for, normalize_mime
from app.core.rate_limit import enforce_rate_limit_or_degrade
from app.services.analytics import anonymous_key, record_event

router = APIRouter(prefix="/responses", tags=["recordings"])

async def connection() -> asyncpg.Connection:
    return await asyncpg.connect(get_settings().database_url)

@router.post("/{response_id}/upload-url", response_model=None, status_code=201)
async def create_upload_grant(response_id: UUID, payload: UploadGrantCreate, current_user: CurrentUserDep) -> dict:
    try:
        extension = extension_for(payload.mime_type)
    except ValueError:
        raise HTTPException(400, "Unsupported audio MIME") from None
    redis = ArqRedis.from_url(get_settings().redis_url)
    try:
        await enforce_rate_limit_or_degrade(redis, str(current_user.id), "upload")
    finally:
        await redis.close()
    db = await connection()
    try:
        row = await db.fetchrow(
            """select r.id,r.session_id,r.status as response_status,s.status as session_status
               from public.responses r join public.practice_sessions s on s.id=r.session_id
               where r.id=$1 and s.user_id=$2""",
            response_id, current_user.id,
        )
        if row is None:
            raise HTTPException(404, "Response not found")
        if row["session_status"] not in ("ready", "preparing", "recording", "uploading"):
            raise HTTPException(409, "Session cannot be uploaded in its current state")
        if row["response_status"] not in ("draft", "recording", "uploaded"):
            raise HTTPException(409, "Response cannot be uploaded in its current state")
        path = f"{current_user.id}/{row['session_id']}/{response_id}.{extension}"
        result = get_admin_supabase().storage.from_("recordings").create_signed_upload_url(path)
        expires_in = 3600
        async with db.transaction():
            await db.execute(
                """insert into public.recordings (response_id,storage_path,mime_type,expires_at,upload_status)
                   values ($1,$2,$3,now()+interval '30 days','pending_upload')
                   on conflict (response_id) do update set storage_path=excluded.storage_path,mime_type=excluded.mime_type,expires_at=excluded.expires_at,upload_status='pending_upload',deleted_at=null""",
                response_id, path, normalize_mime(payload.mime_type),
            )
            await db.execute("update public.responses set status='recording' where id=$1", response_id)
            await db.execute("update public.practice_sessions set status='uploading',updated_at=now() where id=$1", row["session_id"])
        return {"path": path, "token": result["token"], "expires_in": expires_in}
    finally:
        await db.close()


@router.post("/{response_id}/text", response_model=None, status_code=202)
async def submit_text_response(response_id: UUID, payload: TextAnswerCreate, current_user: CurrentUserDep) -> JSONResponse:
    """Accept a typed answer through the same submission, analysis and report pipeline as voice."""
    clean = payload.text.strip()
    if len(clean) < 2:
        raise HTTPException(422, "Answer text is too short")
    redis = ArqRedis.from_url(get_settings().redis_url)
    try:
        await enforce_rate_limit_or_degrade(redis, str(current_user.id), "upload")
    finally:
        await redis.close()
    db = await connection()
    try:
        job = None
        async with db.transaction():
            row = await db.fetchrow(
                """select r.id,r.session_id,r.status,s.user_id,s.status as session_status from public.responses r
                   join public.practice_sessions s on s.id=r.session_id
                   where r.id=$1 and s.user_id=$2 for update of r,s""",
                response_id, current_user.id,
            )
            if row is None:
                raise HTTPException(404, "Response not found")
            if row["status"] == "submitted":
                job_id = await db.fetchval("select id from public.analysis_jobs where session_id=$1 and job_type='analyze_session'", row["session_id"])
                return JSONResponse(status_code=202, content={"session_id": str(row["session_id"]), "status": row["session_status"], "job_id": str(job_id) if job_id else None})
            if row["session_status"] not in ("ready", "preparing", "recording", "uploading"):
                raise HTTPException(409, "Session cannot accept a text answer in its current state")
            if row["status"] not in ("draft", "recording", "uploaded"):
                raise HTTPException(409, "Response cannot accept a text answer in its current state")
            metrics = objective_metrics(0, clean)
            # Typed answers replace any unsubmitted recording grant for this response.
            await db.execute("delete from public.recordings where response_id=$1", response_id)
            await db.execute(
                "update public.responses set transcript=$1,transcript_source='text',metrics=$2::jsonb,status='submitted',submitted_at=now() where id=$3",
                clean, json.dumps(metrics), response_id,
            )
            remaining = await db.fetchval("select count(*) from public.responses where session_id=$1 and status <> 'submitted'", row["session_id"])
            session_status = "processing" if remaining == 0 else "recording"
            await db.execute("update public.practice_sessions set status=$2,updated_at=now() where id=$1", row["session_id"], session_status)
            if remaining == 0:
                job = await db.fetchrow(
                    """insert into public.analysis_jobs (session_id,job_type) values ($1,'analyze_session')
                       on conflict (session_id,job_type) do update set status='queued',run_after=now(),locked_at=null,last_error_code=null,updated_at=now()
                       returning id,attempt_count""",
                    row["session_id"],
                )
        if job is not None:
            settings = get_settings()
            redis = ArqRedis.from_url(settings.redis_url)
            try:
                await enqueue_analysis_job(redis, str(row["session_id"]), str(job["id"]), int(job["attempt_count"]))
            finally:
                await redis.close()
        await record_event(db, user_id=current_user.id, event_name="practice_submitted", anonymous_user_key=anonymous_key(current_user.id), properties={})
        return JSONResponse(status_code=202, content={"session_id": str(row["session_id"]), "status": session_status, "job_id": str(job["id"]) if job else None})
    finally:
        await db.close()

@router.post("/{response_id}/submit", response_model=None, status_code=202)
async def submit_response(response_id: UUID, current_user: CurrentUserDep, idempotency_key: Annotated[str, Header(alias="Idempotency-Key", min_length=8, max_length=100)]) -> JSONResponse:
    db = await connection()
    try:
        async with db.transaction():
            row = await db.fetchrow(
                """select r.id,r.session_id,r.status,s.user_id,s.status as session_status from public.responses r
                   join public.practice_sessions s on s.id=r.session_id
                   where r.id=$1 and s.user_id=$2 for update of r,s""",
                response_id, current_user.id,
            )
            if row is None:
                raise HTTPException(404, "Response not found")
            if row["session_status"] not in ("ready", "preparing", "recording", "uploading", "submitted", "processing"):
                raise HTTPException(409, "Session cannot be submitted in its current state")
            if row["status"] == "submitted":
                job_id = await db.fetchval("select id from public.analysis_jobs where session_id=$1 and job_type='analyze_session'", row["session_id"])
                return JSONResponse(status_code=202, content={"session_id": str(row["session_id"]), "status": row["session_status"], "job_id": str(job_id) if job_id else None})
            if row["status"] not in ("recording", "uploaded"):
                raise HTTPException(409, "Response must be uploaded before submit")
            recording = await db.fetchrow("select * from public.recordings where response_id=$1", response_id)
            if recording is None or recording["upload_status"] != "pending_upload":
                raise HTTPException(409, "Recording is not ready for submit")
            content = await asyncio.to_thread(get_admin_supabase().storage.from_("recordings").download, recording["storage_path"])
            if not content or len(content) > 26214400:
                raise HTTPException(400, "Stored recording size is invalid")
            digest = hashlib.sha256(content).hexdigest()
            await db.execute(
                "update public.recordings set byte_size=$1,sha256=$2,upload_status='uploaded' where id=$3",
                len(content), digest, recording["id"],
            )
            await db.execute("update public.responses set status='submitted',submitted_at=now() where id=$1", response_id)
            remaining = await db.fetchval("select count(*) from public.responses where session_id=$1 and status <> 'submitted'", row["session_id"])
            session_status = "processing" if remaining == 0 else "recording"
            await db.execute("update public.practice_sessions set status=$2,updated_at=now() where id=$1", row["session_id"], session_status)
            job = None
            if remaining == 0:
                job = await db.fetchrow(
                    """insert into public.analysis_jobs (session_id,job_type) values ($1,'analyze_session')
                       on conflict (session_id,job_type) do update set status='queued',run_after=now(),locked_at=null,last_error_code=null,updated_at=now()
                       returning id,attempt_count""",
                    row["session_id"],
                )
        if job is not None:
            settings = get_settings()
            redis = ArqRedis.from_url(settings.redis_url)
            try:
                await enqueue_analysis_job(redis, str(row["session_id"]), str(job["id"]), int(job["attempt_count"]))
            finally:
                await redis.close()
        await record_event(db, user_id=current_user.id, event_name="practice_submitted", anonymous_user_key=anonymous_key(current_user.id), properties={})
        return JSONResponse(status_code=202, content={"session_id": str(row["session_id"]), "status": session_status, "job_id": str(job["id"]) if job else None})
    finally:
        await db.close()
