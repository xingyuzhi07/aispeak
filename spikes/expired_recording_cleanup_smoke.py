"""Run expired-recording cleanup only for one disposable expired object."""
import secrets
from pathlib import Path
from uuid import uuid4
import sys
import asyncpg
import asyncio
import httpx
from supabase import create_client

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.workers.analysis import cleanup_expired_recordings

def read_env() -> dict[str, str]:
    values = {}
    for raw in (ROOT / "backend/.env").read_text(encoding="utf-8").splitlines():
        if raw.strip() and not raw.lstrip().startswith("#") and "=" in raw:
            key, value = raw.split("=", 1)
            values[key.strip()] = value.strip().strip('"').strip("'")
    return values

async def expire_recording(database_url: str, response_id: str) -> str:
    connection = await asyncpg.connect(database_url)
    try:
        recording_id = await connection.fetchval("update public.recordings set expires_at='2020-01-01' where response_id=$1 returning id", response_id)
        if not recording_id:
            raise RuntimeError("专用 recording 不存在")
        return str(recording_id)
    finally:
        await connection.close()

async def recording_status(database_url: str, recording_id: str) -> dict:
    connection = await asyncpg.connect(database_url)
    try:
        row = await connection.fetchrow("select upload_status,deleted_at from public.recordings where id=$1", recording_id)
        return dict(row)
    finally:
        await connection.close()

def main() -> None:
    env = read_env()
    admin = create_client(env["SUPABASE_URL"], env["SUPABASE_SECRET_KEY"])
    client = create_client(env["SUPABASE_URL"], env["SUPABASE_PUBLISHABLE_KEY"])
    user_id = None
    path = None
    deleted = False
    try:
        email = f"expired-{uuid4().hex[:12]}@aispeak.cn"
        password = secrets.token_urlsafe(18)
        user = admin.auth.admin.create_user({"email": email, "password": password, "email_confirm": True}).user
        user_id = user.id
        session = client.auth.sign_in_with_password({"email": email, "password": password}).session
        headers = {"Authorization": f"Bearer {session.access_token}"}
        with httpx.Client(base_url="http://127.0.0.1:8000/api/v1", timeout=45) as api:
            library = api.get("/questions", headers=headers)
            library.raise_for_status()
            created = api.post("/sessions", headers={**headers, "Idempotency-Key": str(uuid4())}, json={"question_id": library.json()["questions"][0]["id"], "mode": "guided"})
            created.raise_for_status()
            response_id = created.json()["responses"][0]["id"]
            grant = api.post(f"/responses/{response_id}/upload-url", headers=headers, json={"mime_type": "audio/wav"})
            grant.raise_for_status()
            path = grant.json()["path"]
            client.storage.from_("recordings").upload_to_signed_url(path, grant.json()["token"], (ROOT / "spikes/input_16k.wav").read_bytes(), {"content-type": "audio/wav"})
            recording_id = asyncio.run(expire_recording(env["DATABASE_URL"], response_id))
            signed = admin.storage.from_("recordings").create_signed_url(path, 3600)
            signed_url = signed["signedURL"] if isinstance(signed, dict) else signed
            asyncio.run(cleanup_expired_recordings({"storage": admin.storage}, only_recording_id=recording_id))
            deleted = True
            status = asyncio.run(recording_status(env["DATABASE_URL"], recording_id))
            if status["upload_status"] != "deleted" or status["deleted_at"] is None:
                raise RuntimeError("专用过期 recording 未标记 deleted")
            if httpx.get(signed_url, timeout=20).status_code < 400:
                raise RuntimeError("过期清理后签名 URL 仍可访问")
        print("专用过期对象集成清理通过：仅指定 recording ID，Storage 删除、DB deleted、签名失效")
    finally:
        if path and not deleted:
            admin.storage.from_("recordings").remove([path])
        if user_id:
            admin.auth.admin.delete_user(user_id)
        print("过期清理测试账号已清理")

if __name__ == "__main__":
    main()
