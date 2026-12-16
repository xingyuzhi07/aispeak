"""Verify real FastAPI ticket, duplex relay, transcript and usage persistence."""
import asyncio
import json
import secrets
import wave
from pathlib import Path
from uuid import uuid4
import asyncpg
import httpx
from supabase import create_client
import websockets

ROOT = Path(__file__).resolve().parents[1]

def read_env() -> dict[str, str]:
    values: dict[str, str] = {}
    for raw in (ROOT / "backend/.env").read_text(encoding="utf-8").splitlines():
        if raw.strip() and not raw.lstrip().startswith("#") and "=" in raw:
            key, value = raw.split("=", 1)
            values[key.strip()] = value.strip().strip('"').strip("'")
    return values

async def main() -> None:
    env = read_env()
    admin = create_client(env["SUPABASE_URL"], env["SUPABASE_SECRET_KEY"])
    client = create_client(env["SUPABASE_URL"], env["SUPABASE_PUBLISHABLE_KEY"])
    user_id = ""
    try:
        email = f"m3-realtime-{uuid4().hex[:10]}@aispeak.cn"
        password = secrets.token_urlsafe(18)
        user = admin.auth.admin.create_user({"email": email, "password": password, "email_confirm": True}).user
        user_id = user.id
        session = client.auth.sign_in_with_password({"email": email, "password": password}).session
        headers = {"Authorization": f"Bearer {session.access_token}"}
        with wave.open(str(ROOT / "spikes/input_16k.wav"), "rb") as audio:
            pcm = audio.readframes(audio.getnframes())
        async with httpx.AsyncClient(base_url="http://127.0.0.1:8001/api/v1", timeout=45) as api:
            library = await api.get("/questions?exam=ielts&task_type=ielts_part_1", headers=headers)
            library.raise_for_status()
            question_id = library.json()["questions"][0]["id"]
            created = await api.post("/sessions", headers={**headers, "Idempotency-Key": str(uuid4())}, json={"question_id": question_id, "mode": "guided"})
            created.raise_for_status()
            session_id = created.json()["id"]
            grant = await api.post(f"/sessions/{session_id}/realtime-ticket", headers=headers)
            if grant.status_code != 201:
                detail = await api.get(f"/sessions/{session_id}", headers=headers)
                raise RuntimeError(f"ticket 失败：{grant.status_code} {grant.text}；session GET={detail.status_code}")
            grant.raise_for_status()
            ticket = grant.json()["ticket"]
            concurrent = await api.post(f"/sessions/{session_id}/realtime-ticket", headers=headers)
            if concurrent.status_code != 429:
                raise RuntimeError("并发 ticket 未被拒绝")
            print("ticket 与并发限制: 已设置")
            closed_usage = None
            transcript_events = 0
            url = f"ws://127.0.0.1:8001/ws/realtime/{session_id}?ticket={ticket}"
            async with websockets.connect(url, ping_interval=20, ping_timeout=20, origin=None) as ws:
                async def receive_events():
                    nonlocal closed_usage, transcript_events
                    async for message in ws:
                        if isinstance(message, bytes):
                            continue
                        event = json.loads(message)
                        action = event.get("action", "")
                        if "transcript" in action:
                            transcript_events += 1
                        if action == "session.closed":
                            closed_usage = event["data"].get("usage")
                receiver = asyncio.create_task(receive_events())
                try:
                    for offset in range(0, len(pcm), 640):
                        await ws.send(pcm[offset:offset + 640])
                        await asyncio.sleep(0.02)
                    await ws.send(json.dumps({"action": "session.close"}))
                    await asyncio.wait_for(receiver, timeout=10)
                finally:
                    receiver.cancel()
                    await asyncio.gather(receiver, return_exceptions=True)
            if not closed_usage or not transcript_events:
                raise RuntimeError("未收到真实转写或 closed usage")
            print(f"MOSS 双工与 usage: 已设置（transcript_events={transcript_events}；usage={closed_usage}）")
            connection = await asyncpg.connect(env["DATABASE_URL"])
            try:
                turns = await connection.fetchval("select count(*) from public.turns where session_id=$1", session_id)
                usage_count = await connection.fetchval("select count(*) from public.usage_events where session_id=$1 and provider='moss'", session_id)
                provider_id = await connection.fetchval("select provider_session_id from public.practice_sessions where id=$1", session_id)
                print(f"持久化检查: turns={turns}；usage_events={usage_count}；provider_session_id={provider_id}")
                if not turns or not usage_count or not provider_id:
                    raise RuntimeError("转写/provider_session_id/usage 未持久化")
                print(f"持久化: 已设置（turns={turns}；usage_events={usage_count}）")
            finally:
                await connection.close()
    finally:
        if user_id:
            try:
                admin.auth.admin.delete_user(user_id)
                print("测试用户与关联数据: 已清理")
            except Exception as exc:
                print(f"测试用户清理超时: {type(exc).__name__}")

if __name__ == "__main__":
    asyncio.run(main())
