from datetime import date
from typing import Literal
import asyncio
import json
import asyncpg
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from app.core.config import get_settings
from app.core.security import CurrentUserDep
from app.core.supabase import get_admin_supabase
from app.services.quotas import ANALYSIS_FREE_PER_MONTH, REALTIME_FREE_MS_PER_MONTH

router = APIRouter(prefix="/me", tags=["profile"])

class ProfilePatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nickname: str | None = Field(default=None, min_length=1, max_length=40)
    target_exam: Literal["ielts", "toefl"] | None = None
    target_band: float | None = Field(default=None, ge=0, le=9)
    exam_date: date | None = None
    feedback_language: str | None = Field(default=None, max_length=20)

class AccountDeleteConfirm(BaseModel):
    model_config = ConfigDict(extra="forbid")
    confirmation: Literal["DELETE_MY_ACCOUNT"]

async def connection() -> asyncpg.Connection:
    return await asyncpg.connect(get_settings().database_url)

async def ensure_profile(db: asyncpg.Connection, user_id) -> None:
    await db.execute("insert into public.profiles (id) values ($1) on conflict (id) do nothing", user_id)

@router.get("", response_model=None)
async def read_profile(current_user: CurrentUserDep) -> dict:
    db = await connection()
    try:
        await ensure_profile(db, current_user.id)
        row = await db.fetchrow(
            "select id,nickname,target_exam,target_band,exam_date,feedback_language,role from public.profiles where id=$1",
            current_user.id,
        )
        return dict(row)
    finally:
        await db.close()

@router.get("/quota", response_model=None)
async def read_quota(current_user: CurrentUserDep) -> dict:
    db = await connection()
    try:
        row = await db.fetchrow(
            """select
                 count(distinct session_id) filter (where provider='deepseek' and event_type='analysis') as analysis_used,
                 coalesce(sum(quantity) filter (where provider='moss' and event_type='realtime'), 0) as realtime_used_ms
               from public.usage_events
               where user_id=$1 and created_at >= date_trunc('month', now())""",
            current_user.id,
        )
        analysis_used = int(row["analysis_used"])
        realtime_used_ms = int(row["realtime_used_ms"])
        return {
            "analysis_used": analysis_used,
            "analysis_limit": ANALYSIS_FREE_PER_MONTH,
            "analysis_remaining": max(0, ANALYSIS_FREE_PER_MONTH - analysis_used),
            "realtime_used_ms": realtime_used_ms,
            "realtime_limit_ms": REALTIME_FREE_MS_PER_MONTH,
            "realtime_remaining_ms": max(0, REALTIME_FREE_MS_PER_MONTH - realtime_used_ms),
        }
    finally:
        await db.close()

@router.patch("", response_model=None)
async def update_profile(payload: ProfilePatch, current_user: CurrentUserDep) -> dict:
    db = await connection()
    try:
        await ensure_profile(db, current_user.id)
        values = payload.model_dump(exclude_unset=True)
        if values:
            assignments = [f"{key}=${index}" for index, key in enumerate(values, start=2)]
            assignments.append("updated_at=now()")
            row = await db.fetchrow(
                f"update public.profiles set {', '.join(assignments)} where id=$1 returning id,nickname,target_exam,target_band,exam_date,feedback_language,role",
                current_user.id, *values.values(),
            )
            return dict(row)
        return await read_profile(current_user)
    finally:
        await db.close()

@router.delete("", response_model=None, status_code=202)
async def delete_account(_payload: AccountDeleteConfirm, current_user: CurrentUserDep) -> dict:
    db = await connection()
    try:
        paths = [row["storage_path"] for row in await db.fetch("select r.storage_path from public.recordings r join public.responses p on p.id=r.response_id join public.practice_sessions s on s.id=p.session_id where s.user_id=$1", current_user.id)]
        audit_id = await db.fetchval(
            "insert into public.admin_audit_logs (admin_id,action,target_type,target_id,detail) values ($1,'account_deletion_requested','user',$2,$3::jsonb) returning id",
            current_user.id, str(current_user.id), json.dumps({"status": "requested"}),
        )
        try:
            if paths:
                await asyncio.to_thread(get_admin_supabase().storage.from_("recordings").remove, paths)
            await asyncio.to_thread(get_admin_supabase().auth.admin.delete_user, str(current_user.id))
        except Exception as exc:
            print(f"Account deletion failed: {type(exc).__name__}")
            await db.execute("update public.admin_audit_logs set detail=jsonb_set(detail,'{status}','\"failed\"'::jsonb) where id=$1", audit_id)
            raise HTTPException(503, "Account deletion failed") from exc
        await db.execute("update public.admin_audit_logs set detail=jsonb_set(detail,'{status}','\"deleted\"'::jsonb) where id=$1", audit_id)
        return {"status": "deleted", "audit_id": audit_id}
    finally:
        await db.close()
