import asyncio
import json
import logging
from uuid import UUID
import asyncpg
from arq import ArqRedis
from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from app.core.config import get_settings
from app.core.problems import api_problem
from app.core.realtime_tickets import consume_ticket, issue_ticket, release_active, refresh_active
from app.core.rate_limit import RATE_LIMIT_TIMEOUT_SECONDS, enforce_rate_limit
from app.services.quotas import assert_realtime_quota
from app.core.security import CurrentUserDep
from app.core.json_values import parse_json
from app.integrations.moss_live import relay_realtime

logger = logging.getLogger(__name__)
router = APIRouter(tags=["realtime"])
websocket_router = APIRouter()

async def connection() -> asyncpg.Connection:
    return await asyncpg.connect(get_settings().database_url)

def is_strict_monologue(rules: dict) -> bool:
    return rules.get("mode") == "strict" and rules.get("task_type") in {"ielts_part_2", "listen_and_repeat"}

def examiner_prompt(rules: dict) -> str:
    if is_strict_monologue(rules):
        return "You are an English speaking examiner. Play only the pre-recorded task flow. Do not ask follow-up questions, add commentary, or interrupt the candidate. Only transcribe candidate speech."
    if rules.get("mode") == "strict":
        return "You are an English speaking examiner. Follow the task rules and never interrupt the candidate or ask follow-up questions."
    return "You are a friendly English speaking examiner. Follow the task rules. After the candidate finishes an answer, briefly acknowledge and ask one short natural follow-up question about a detail they mentioned; allow at most two contextual follow-up questions in total. Keep your turns brief and always in English."

class RealtimeEventStore:
    def __init__(self, session_id: UUID, user_id: UUID):
        self.session_id = session_id
        self.user_id = user_id
        self.queue: asyncio.Queue[dict] = asyncio.Queue(maxsize=256)
        self.db = None
        self.task = asyncio.create_task(self.flush())

    async def enqueue(self, event: dict) -> None:
        await self.queue.put(event)

    async def _db(self):
        if self.db is None:
            self.db = await connection()
        return self.db

    async def close(self) -> None:
        if self.db is not None:
            try:
                await self.db.close()
            finally:
                self.db = None

    async def persist(self, event: dict) -> None:
        action = event.get("action")
        data = event.get("data", {})
        # Intermediate transcript updates are overwritten by the following done/revised event.
        # Skipping them keeps the event queue small so session.closed usage is never dropped.
        if action in {"input.transcript.updated", "output.transcript.updated", "response.audio.context", "response.audio.started", "response.audio.done", "response.created", "response.ended", "input.speech.started", "input.speech.stopped", "input.completed"}:
            return
        db = await self._db()
        try:
            if action == "session_attached":
                await db.execute("update public.practice_sessions set provider_session_id=$1,updated_at=now() where id=$2 and user_id=$3", data.get("session_id"), self.session_id, self.user_id)
            elif action in {"input.transcript.done", "output.transcript.done", "input.transcript.revised", "output.transcript.revised"}:
                role = "user" if action.startswith("input") else "assistant"
                seq = int(data.get("turn", data.get("seq", 0)) or 0)
                revision = int(data.get("revision", 0) or 0)
                await db.execute(
                    """insert into public.turns (session_id,provider_turn_id,role,seq,text,is_final,revision)
                       values ($1,$2,$3,$4,$5,$6,$7)
                       on conflict (session_id,seq,revision) do update set text=excluded.text,is_final=excluded.is_final,provider_turn_id=excluded.provider_turn_id""",
                    self.session_id, str(data.get("turn_id", data.get("turn", ""))), role, seq, str(data.get("text", "")), action.endswith(".done"), revision,
                )
            elif action == "session.closed":
                usage = data.get("usage", {})
                await db.execute(
                    """insert into public.usage_events (user_id,session_id,provider,event_type,quantity,unit,provider_usage)
                       values ($1,$2,'moss','realtime',$3,'milliseconds',$4::jsonb)""",
                    self.user_id, self.session_id, usage.get("audio_duration_ms", 0), json.dumps(usage),
                )
                await db.execute("update public.practice_sessions set status='ready',updated_at=now() where id=$1 and user_id=$2 and status in ('ready','preparing','recording')", self.session_id, self.user_id)
        except Exception:
            await self.close()
            raise

    async def flush(self) -> None:
        while True:
            event = await self.queue.get()
            try:
                await self.persist(event)
            except Exception as exc:
                print(f"Realtime persist error: {type(exc).__name__}")
            finally:
                self.queue.task_done()

    async def drain(self) -> None:
        await asyncio.wait_for(self.queue.join(), timeout=10)

@router.post("/sessions/{session_id}/realtime-ticket", response_model=None, status_code=201)
async def create_realtime_ticket(session_id: UUID, current_user: CurrentUserDep) -> dict:
    db = await connection()
    try:
        row = await db.fetchrow("select id,status from public.practice_sessions where id=$1 and user_id=$2", session_id, current_user.id)
        if row is None:
            raise HTTPException(404, "Session not found")
        if row["status"] not in ("ready", "recording", "uploading"):
            raise HTTPException(409, "Session is not ready for realtime")
        redis = ArqRedis.from_url(get_settings().redis_url)
        try:
            await assert_realtime_quota(db, current_user.id)
            await asyncio.wait_for(
                enforce_rate_limit(redis, str(current_user.id), "realtime-ticket"),
                timeout=RATE_LIMIT_TIMEOUT_SECONDS,
            )
            ticket = await asyncio.wait_for(
                issue_ticket(redis, current_user.id, session_id),
                timeout=RATE_LIMIT_TIMEOUT_SECONDS,
            )
        except RuntimeError as exc:
            if str(exc) == "REALTIME_CONCURRENT_LIMIT":
                raise HTTPException(429, "A realtime connection is already active") from None
            raise
        except HTTPException:
            raise
        except Exception as exc:
            logger.warning("Realtime ticket unavailable: type=%s", type(exc).__name__)
            raise api_problem(503, "REALTIME_UNAVAILABLE", "实时反馈服务暂时不可用，录音会继续，提交后统一转写分析。") from None
        finally:
            await redis.close()
        return {"ticket": ticket, "expires_in": 30, "ws_url": f"/ws/realtime/{session_id}?ticket={ticket}"}
    finally:
        await db.close()

@websocket_router.websocket("/ws/realtime/{session_id}")
async def realtime(websocket: WebSocket, session_id: UUID, ticket: str):
    redis = websocket.app.state.redis
    consumed = await consume_ticket(redis, ticket, session_id)
    if consumed is None:
        logger.info("Realtime ticket rejected")
        await websocket.close(code=4401)
        return
    user_id, lease = consumed
    db = await connection()
    try:
        practice = await db.fetchrow("select id,provider_session_id,rules_snapshot from public.practice_sessions where id=$1 and user_id=$2", session_id, user_id)
    finally:
        await db.close()
    if practice is None:
        await release_active(redis, user_id, session_id, lease)
        await websocket.close(code=4404)
        return
    await websocket.accept()
    store = RealtimeEventStore(session_id, user_id)
    refresh_task = asyncio.create_task(refresh_active(redis, user_id, session_id, lease))
    rules = parse_json(practice["rules_snapshot"])
    prompt = examiner_prompt(rules)
    try:
        await relay_realtime(websocket, user_id, practice["provider_session_id"], prompt, store.enqueue, allow_assistant_output=not is_strict_monologue(rules))
    except WebSocketDisconnect:
        pass
    except Exception as exc:
        logger.warning("Realtime relay ended unexpectedly: type=%s", type(exc).__name__)
    finally:
        refresh_task.cancel()
        await asyncio.gather(refresh_task, return_exceptions=True)
        await release_active(redis, user_id, session_id, lease)
        try:
            await store.drain()
        except TimeoutError:
            pass
        store.task.cancel()
        await asyncio.gather(store.task, return_exceptions=True)
        await store.close()
        if websocket.client_state.name != "DISCONNECTED":
            try:
                await websocket.close()
            except Exception:
                pass
