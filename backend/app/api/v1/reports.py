import asyncio
import json
from typing import Annotated
from uuid import UUID
import asyncpg
from arq import ArqRedis
from fastapi import APIRouter, Header, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from app.core.config import get_settings
from app.core.jobs import enqueue_analysis_job
from app.core.json_values import parse_json
from app.core.security import CurrentUserDep
from app.core.supabase import get_admin_supabase
from app.services.analytics import anonymous_key, record_event

router = APIRouter(tags=["reports and retries"])

async def connection() -> asyncpg.Connection:
    return await asyncpg.connect(get_settings().database_url)

def report_payload(row: dict) -> dict:
    return {
        "id": str(row["id"]), "session_id": str(row["session_id"]), "question_id": str(row["question_id"]) if row.get("question_id") else None, "schema_version": row["schema_version"], "scope": row["scope"],
        "raw_score_estimate": float(row["raw_score_estimate"]) if row["raw_score_estimate"] is not None else None,
        "section_band_estimate": float(row["section_band_estimate"]) if row["section_band_estimate"] is not None else None,
        "confidence": row["confidence"], "metrics": parse_json(row["metrics"]), "dimensions": parse_json(row["dimensions"]),
        "strengths": parse_json(row["strengths"]), "improvements": parse_json(row["improvements"]), "citations": parse_json(row["citations"]),
        "unassessed_dimensions": row["unassessed_dimensions"], "prompt_version": row["prompt_version"], "rubric_version": row["rubric_version"],
        "model_id": row["model_id"], "model_version": row["model_version"], "created_at": row["created_at"].isoformat(),
        "transcript": row.get("transcript"),
        "disclaimer": "AI 练习反馈，非官方成绩。",
    }

@router.get("/reports", response_model=None)
async def list_reports(current_user: CurrentUserDep, cursor: UUID | None = None, limit: int = 20) -> dict:
    values: list = [current_user.id]
    cursor_sql = "and r.id > $2" if cursor else ""
    if cursor:
        values.append(cursor)
    values.append(limit)
    db = await connection()
    try:
        rows = await db.fetch(
            f"""select r.*,q.exam,q.task_type,q.title,s.mode,s.retry_of_session_id from public.reports r
                join public.practice_sessions s on s.id=r.session_id
                join public.questions q on q.id=s.question_id
                where s.user_id=$1 {cursor_sql} order by r.id limit ${len(values)}""",
            *values,
        )
        return {"reports": [{**report_payload(dict(row)), "exam": row["exam"], "task_type": row["task_type"], "title": row["title"], "mode": row["mode"], "retry_of_session_id": str(row["retry_of_session_id"]) if row["retry_of_session_id"] else None} for row in rows], "next_cursor": str(rows[-1]["id"]) if len(rows) == limit else None}
    finally:
        await db.close()

@router.get("/reports/{report_id}", response_model=None)
async def get_report(report_id: UUID, current_user: CurrentUserDep) -> dict:
    db = await connection()
    try:
        row = await db.fetchrow(
            """select r.*,q.id as question_id,q.exam,q.task_type,q.title from public.reports r
               join public.practice_sessions s on s.id=r.session_id
               join public.questions q on q.id=s.question_id where r.id=$1 and s.user_id=$2""",
            report_id, current_user.id,
        )
        if row is None:
            raise HTTPException(404, "Report not found")
        transcripts = await db.fetch("select transcript from public.responses where session_id=$1 order by seq", row["session_id"])
        row_dict = dict(row)
        row_dict["transcript"] = "\n".join(item["transcript"] for item in transcripts if item["transcript"])
        await record_event(db, user_id=current_user.id, event_name="report_viewed", anonymous_user_key=anonymous_key(current_user.id), properties={"exam": row["exam"], "task_type": row["task_type"]})
        return {**report_payload(row_dict), "exam": row["exam"], "task_type": row["task_type"], "title": row["title"]}
    finally:
        await db.close()

@router.post("/sessions/{session_id}/retry-analysis", response_model=None, status_code=202)
async def retry_analysis(session_id: UUID, current_user: CurrentUserDep) -> dict:
    db = await connection()
    try:
        row = await db.fetchrow("select id,status from public.practice_sessions where id=$1 and user_id=$2", session_id, current_user.id)
        if row is None:
            raise HTTPException(404, "Session not found")
        if row["status"] != "failed":
            raise HTTPException(409, "Only failed analysis can be retried")
        async with db.transaction():
            job = await db.fetchrow(
                """update public.analysis_jobs
                   set status='queued',run_after=now(),locked_at=null,last_error_code=null,
                       max_attempts=GREATEST(max_attempts,attempt_count+1),updated_at=now()
                   where session_id=$1 and job_type='analyze_session' returning id,attempt_count""",
                session_id,
            )
            if job is None:
                raise HTTPException(409, "Analysis job not found for this session")
            # A failed attempt may leave already-transcribed responses behind; the worker
            # claim query requires every response to be 'submitted' again before it runs.
            await db.execute(
                "update public.responses set status='submitted' where session_id=$1 and status='transcribed'",
                session_id,
            )
            await db.execute("update public.practice_sessions set status='processing',failure_code=null,updated_at=now() where id=$1", session_id)
        redis = ArqRedis.from_url(get_settings().redis_url)
        try:
            await enqueue_analysis_job(redis, str(session_id), str(job["id"]), int(job["attempt_count"]))
        finally:
            await redis.close()
        return {"session_id": str(session_id), "status": "processing", "job_id": str(job["id"])}
    finally:
        await db.close()

@router.post("/sessions/{session_id}/retry", response_model=None, status_code=201)
async def retry_session(session_id: UUID, current_user: CurrentUserDep, idempotency_key: Annotated[str, Header(alias="Idempotency-Key", min_length=8, max_length=100)]) -> JSONResponse:
    db = await connection()
    try:
        original = await db.fetchrow("select * from public.practice_sessions where id=$1 and user_id=$2", session_id, current_user.id)
        if original is None:
            raise HTTPException(404, "Session not found")
        if original["status"] != "completed":
            raise HTTPException(409, "Only completed sessions can be retried")
        existing = await db.fetchval("select id from public.practice_sessions where user_id=$1 and idempotency_key=$2", current_user.id, idempotency_key)
        if existing:
            return JSONResponse(status_code=200, content={"id": str(existing), "retry_of_session_id": str(session_id), "status": "ready"})
        report = await db.fetchrow("select improvements from public.reports where session_id=$1", session_id)
        focus = None
        if report:
            improvements = parse_json(report["improvements"])
            if improvements:
                focus = improvements[0].get("dimension")
        snapshot = parse_json(original["rules_snapshot"])
        snapshot["retry_focus_dimension"] = focus
        async with db.transaction():
            new_id = await db.fetchval(
                """insert into public.practice_sessions (
                     user_id,question_id,retry_of_session_id,mode,status,rules_snapshot,rubric_version,prompt_version,idempotency_key
                   ) values ($1,$2,$3,$4,'ready',$5::jsonb,$6,$7,$8) returning id""",
                current_user.id, original["question_id"], session_id, original["mode"], json.dumps(snapshot, ensure_ascii=False),
                original["rubric_version"], original["prompt_version"], idempotency_key,
            )
            await db.execute(
                """insert into public.responses (session_id,question_item_id,seq)
                   select $1,question_item_id,seq from public.responses where session_id=$2 order by seq""",
                new_id, session_id,
            )
        await record_event(db, user_id=current_user.id, event_name="retry_started", anonymous_user_key=anonymous_key(current_user.id), properties={"mode": "retry"})
        return JSONResponse(status_code=201, content={"id": str(new_id), "retry_of_session_id": str(session_id), "retry_focus_dimension": focus, "status": "ready"})
    finally:
        await db.close()

@router.delete("/recordings/{recording_id}", status_code=204)
async def delete_recording(recording_id: UUID, current_user: CurrentUserDep) -> None:
    db = await connection()
    try:
        row = await db.fetchrow(
            """select r.id,r.storage_path,s.id as session_id from public.recordings r
               join public.responses p on p.id=r.response_id
               join public.practice_sessions s on s.id=p.session_id
               where r.id=$1 and s.user_id=$2 and r.deleted_at is null""",
            recording_id, current_user.id,
        )
        if row is None:
            raise HTTPException(404, "Recording not found")
        await asyncio.to_thread(get_admin_supabase().storage.from_("recordings").remove, [row["storage_path"]])
        async with db.transaction():
            await db.execute("update public.recordings set upload_status='deleted',deleted_at=now() where id=$1", recording_id)
            await db.execute("update public.practice_sessions set status='cancelled',updated_at=now() where id=$1 and status in ('processing','submitted','uploading')", row["session_id"])
        await record_event(db, user_id=current_user.id, event_name="recording_deleted", anonymous_user_key=anonymous_key(current_user.id), properties={})
    finally:
        await db.close()

class FeedbackCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    rating: int = Field(ge=1, le=5)
    comment: str | None = Field(default=None, max_length=2000)

@router.post("/reports/{report_id}/feedback", response_model=None, status_code=201)
async def submit_feedback(report_id: UUID, payload: FeedbackCreate, current_user: CurrentUserDep) -> dict:
    db = await connection()
    try:
        exists = await db.fetchval("select r.id from public.reports r join public.practice_sessions s on s.id=r.session_id where r.id=$1 and s.user_id=$2", report_id, current_user.id)
        if not exists:
            raise HTTPException(404, "Report not found")
        feedback_id = await db.fetchval(
            "insert into public.report_feedback (report_id,user_id,rating,comment) values ($1,$2,$3,$4) returning id",
            report_id, current_user.id, payload.rating, payload.comment,
        )
        await record_event(db, user_id=current_user.id, event_name="feedback_rated", anonymous_user_key=anonymous_key(current_user.id), properties={"mode": str(payload.rating)})
        return {"id": str(feedback_id), "status": "recorded"}
    finally:
        await db.close()
