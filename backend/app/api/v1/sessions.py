from typing import Annotated
from uuid import UUID
import asyncpg
from fastapi import APIRouter, Header, HTTPException
from fastapi.responses import JSONResponse
from app.core.config import get_settings
from app.core.json_values import parse_json
from app.core.rate_limit import enforce_rate_limit_or_degrade
from app.services.quotas import assert_analysis_quota
from app.services.analytics import anonymous_key, record_event
import json
from arq import ArqRedis
from app.core.security import CurrentUserDep
from app.models.practice import SessionCreate, SessionCancel

router = APIRouter(prefix="/sessions", tags=["practice sessions"])

async def connection() -> asyncpg.Connection:
    return await asyncpg.connect(get_settings().database_url)

def build_rules_snapshot(question: dict, items: list[dict], mode: str, prompt_version: str = "practice_v1") -> dict:
    return {
        "exam": question["exam"], "task_type": question["task_type"], "mode": mode,
        "rubric_version": question["rubric_version"], "prompt_version": prompt_version,
        "items": [{"seq": item["seq"], "prompt_text": item["prompt_text"], "prompt_audio_path": item["prompt_audio_path"], "prep_seconds": item["prep_seconds"], "speak_seconds": item["speak_seconds"]} for item in items],
    }

async def session_payload(db: asyncpg.Connection, session_id: UUID, user_id: UUID) -> dict:
    row = await db.fetchrow("select * from public.practice_sessions where id=$1 and user_id=$2", session_id, user_id)
    if row is None:
        raise HTTPException(404, "Session not found")
    responses = await db.fetch("select id,seq,status,transcript,metrics,submitted_at from public.responses where session_id=$1 order by seq", session_id)
    response_items = []
    for item in responses:
        recording = await db.fetchrow("select id,upload_status,expires_at,deleted_at from public.recordings where response_id=$1", item["id"])
        response_items.append({
            "id": str(item["id"]), "seq": item["seq"], "status": item["status"], "transcript": item["transcript"],
            "metrics": parse_json(item["metrics"]), "submitted_at": item["submitted_at"].isoformat() if item["submitted_at"] else None,
            "recording_id": str(recording["id"]) if recording else None,
            "recording_status": recording["upload_status"] if recording else None,
        })
    report = await db.fetchrow("select id,schema_version,scope,raw_score_estimate,section_band_estimate,confidence,created_at from public.reports where session_id=$1", session_id)
    question = await db.fetchrow("select exam,task_type,title,topic,scoring_points from public.questions where id=$1", row["question_id"])
    return {
        "id": str(row["id"]), "question_id": str(row["question_id"]), "retry_of_session_id": str(row["retry_of_session_id"]) if row["retry_of_session_id"] else None,
        "mode": row["mode"], "status": row["status"], "rules_snapshot": parse_json(row["rules_snapshot"]),
        "question": {"exam": question["exam"], "task_type": question["task_type"], "title": question["title"], "topic": question["topic"], "scoring_points": parse_json(question["scoring_points"])},
        "failure_code": row["failure_code"], "created_at": row["created_at"].isoformat(), "completed_at": row["completed_at"].isoformat() if row["completed_at"] else None,
        "responses": response_items,
        "report": dict(report) if report else None,
    }

@router.post("", response_model=None, status_code=201)
async def create_session(payload: SessionCreate, current_user: CurrentUserDep, idempotency_key: Annotated[str, Header(alias="Idempotency-Key", min_length=8, max_length=100)]) -> JSONResponse:
    redis = ArqRedis.from_url(get_settings().redis_url)
    try:
        await enforce_rate_limit_or_degrade(redis, str(current_user.id), "sessions")
    finally:
        await redis.close()
    db = await connection()
    try:
        existing = await db.fetchval("select id from public.practice_sessions where user_id=$1 and idempotency_key=$2", current_user.id, idempotency_key)
        if existing:
            return JSONResponse(status_code=200, content=await session_payload(db, existing, current_user.id))
        question = await db.fetchrow("select * from public.questions where id=$1 and status='published' and exam_version in ('ielts_current','toefl_2026')", payload.question_id)
        if question is None:
            raise HTTPException(404, "Question not found")
        await assert_analysis_quota(db, current_user.id)
        allowed_modes = parse_json(question["instructions"]).get("allowed_modes", [])
        if payload.mode not in allowed_modes:
            raise HTTPException(409, "Practice mode is not allowed for this question")
        items = await db.fetch("select * from public.question_items where question_id=$1 order by seq", payload.question_id)
        if not items:
            raise HTTPException(409, "Question has no items")
        snapshot = build_rules_snapshot(dict(question), [dict(item) for item in items], payload.mode)
        async with db.transaction():
            session_id = await db.fetchval(
                """insert into public.practice_sessions (user_id,question_id,mode,status,rules_snapshot,rubric_version,prompt_version,idempotency_key)
                   values ($1,$2,$3,'ready',$4::jsonb,$5,$6,$7) returning id""",
                current_user.id, payload.question_id, payload.mode, json.dumps(snapshot, ensure_ascii=False),
                question["rubric_version"], snapshot["prompt_version"], idempotency_key,
            )
            for item in items:
                await db.execute("insert into public.responses (session_id,question_item_id,seq) values ($1,$2,$3)", session_id, item["id"], item["seq"])
        await record_event(db, user_id=current_user.id, event_name="practice_started", anonymous_user_key=anonymous_key(current_user.id), properties={"exam": question["exam"], "task_type": question["task_type"], "mode": payload.mode, "prompt_version": snapshot["prompt_version"], "rubric_version": snapshot["rubric_version"]})
        return JSONResponse(status_code=201, content=await session_payload(db, session_id, current_user.id))
    finally:
        await db.close()

@router.get("/{session_id}", response_model=None)
async def get_session(session_id: UUID, current_user: CurrentUserDep) -> dict:
    db = await connection()
    try:
        return await session_payload(db, session_id, current_user.id)
    finally:
        await db.close()

@router.post("/{session_id}/cancel", response_model=None)
async def cancel_session(session_id: UUID, payload: SessionCancel, current_user: CurrentUserDep) -> dict:
    db = await connection()
    try:
        async with db.transaction():
            row = await db.fetchrow("select id,mode,status from public.practice_sessions where id=$1 and user_id=$2 for update", session_id, current_user.id)
            if row is None:
                raise HTTPException(404, "Session not found")
            if row["status"] in ("cancelled", "interrupted"):
                return {"id": str(session_id), "status": row["status"], "mode": row["mode"]}
            if row["status"] not in ("draft", "ready", "preparing", "recording", "uploading"):
                raise HTTPException(409, "Session cannot be cancelled in its current state")
            status = "interrupted" if row["mode"] == "strict" else "cancelled"
            await db.execute("update public.practice_sessions set status=$2,updated_at=now() where id=$1", session_id, status)
        return {"id": str(session_id), "status": status, "mode": row["mode"], "reason": payload.reason}
    finally:
        await db.close()
