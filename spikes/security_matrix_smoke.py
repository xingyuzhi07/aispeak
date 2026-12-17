"""Zero-paid two-user authorization and storage acceptance with disposable fixtures."""
import hashlib
import secrets
import time
import asyncio
from pathlib import Path
from uuid import uuid4
import asyncpg
import httpx
import redis
from supabase import create_client

ROOT = Path(__file__).resolve().parents[1]
API_URL = "http://127.0.0.1:8000/api/v1"

def read_env() -> dict[str, str]:
    values: dict[str, str] = {}
    for raw in (ROOT / "backend/.env").read_text(encoding="utf-8").splitlines():
        if raw.strip() and not raw.lstrip().startswith("#") and "=" in raw:
            key, value = raw.split("=", 1)
            values[key.strip()] = value.strip().strip('"').strip("'")
    return values

def expect_status(response: httpx.Response, expected: int, label: str) -> None:
    if response.status_code != expected:
        raise RuntimeError(f"{label}: expected {expected}, got {response.status_code}")

async def insert_permission_report(database_url: str, session_id: str) -> str:
    connection = await asyncpg.connect(database_url)
    try:
        report_id = await connection.fetchval(
            """insert into public.reports (session_id,schema_version,scope,confidence,prompt_version,rubric_version,model_id)
               values ($1,'permission-fixture','single_response','low','fixture','fixture','permission-fixture') returning id""",
            session_id,
        )
        return str(report_id)
    finally:
        await connection.close()

async def set_session_mode(database_url: str, session_id: str, mode: str) -> None:
    connection = await asyncpg.connect(database_url)
    try:
        await connection.execute("update public.practice_sessions set mode=$2 where id=$1", session_id, mode)
    finally:
        await connection.close()

def main() -> None:
    env = read_env()
    admin = create_client(env["SUPABASE_URL"], env["SUPABASE_SECRET_KEY"])
    client = create_client(env["SUPABASE_URL"], env["SUPABASE_PUBLISHABLE_KEY"])
    users: list[str] = []
    paths: set[str] = set()
    try:
        tokens: list[str] = []
        for label in ("a", "b"):
            email = f"security-{label}-{uuid4().hex[:10]}@aispeak.cn"
            password = secrets.token_urlsafe(18)
            user = admin.auth.admin.create_user({"email": email, "password": password, "email_confirm": True}).user
            users.append(user.id)
            session = client.auth.sign_in_with_password({"email": email, "password": password}).session
            tokens.append(session.access_token)
        headers_a = {"Authorization": f"Bearer {tokens[0]}"}
        headers_b = {"Authorization": f"Bearer {tokens[1]}"}
        with httpx.Client(base_url=API_URL, timeout=60) as api:
            library = api.get("/questions", headers=headers_a)
            library.raise_for_status()
            question_id = library.json()["questions"][0]["id"]
            created = api.post("/sessions", headers={**headers_a, "Idempotency-Key": str(uuid4())}, json={"question_id": question_id, "mode": "guided"})
            created.raise_for_status()
            session_id = created.json()["id"]
            response_id = created.json()["responses"][0]["id"]
            invalid_mime = api.post(f"/responses/{response_id}/upload-url", headers=headers_a, json={"mime_type": "text/plain"})
            expect_status(invalid_mime, 400, "伪造 MIME")
            grant = api.post(f"/responses/{response_id}/upload-url", headers=headers_a, json={"mime_type": "audio/wav"})
            grant.raise_for_status()
            grant_path = grant.json()["path"]
            paths.add(grant_path)
            if grant_path != f"{users[0]}/{session_id}/{response_id}.wav":
                raise RuntimeError("Storage 路径不符合 user/session/response 规则")
            forbidden_checks = [
                ("session", api.get(f"/sessions/{session_id}", headers=headers_b)),
                ("upload-url", api.post(f"/responses/{response_id}/upload-url", headers=headers_b, json={"mime_type": "audio/wav"})),
                ("realtime-ticket", api.post(f"/sessions/{session_id}/realtime-ticket", headers=headers_b)),
            ]
            for label, response in forbidden_checks:
                expect_status(response, 404, f"跨用户 {label}")
            report_id = asyncio.run(insert_permission_report(env["DATABASE_URL"], session_id))
            expect_status(api.get(f"/reports/{report_id}", headers=headers_b), 404, "跨用户 report")
            recording_id = api.get(f"/sessions/{session_id}", headers=headers_a).json()["responses"][0]["recording_id"]
            expect_status(api.delete(f"/recordings/{recording_id}", headers=headers_b), 404, "跨用户 recording")
            expect_status(api.get(f"/sessions/{session_id}"), 401, "匿名 session")
            expect_status(api.get(f"/reports/{report_id}"), 401, "匿名 report")
            try:
                client.storage.from_("recordings").upload(f"{users[0]}/{session_id}/foreign-write.wav", b"not audio", {"content-type": "audio/wav"})
            except Exception:
                pass
            else:
                raise RuntimeError("他用户 Storage 路径未被拒绝")
            empty_path = grant_path
            try:
                admin.storage.from_("recordings").upload(empty_path, b"", {"content-type": "audio/wav"})
            except Exception:
                pass
            else:
                empty_submit = api.post(f"/responses/{response_id}/submit", headers={**headers_a, "Idempotency-Key": response_id})
                expect_status(empty_submit, 400, "空文件 submit")
            oversized_path = f"{users[0]}/{session_id}/oversized.wav"
            try:
                admin.storage.from_("recordings").upload(oversized_path, b"\0" * 26214401, {"content-type": "audio/wav"})
            except Exception:
                pass
            else:
                paths.add(oversized_path)
                raise RuntimeError("超过 25 MiB 的对象未被存储拒绝")
            first_ticket = api.post(f"/sessions/{session_id}/realtime-ticket", headers=headers_a)
            first_ticket.raise_for_status()
            second_ticket = api.post(f"/sessions/{session_id}/realtime-ticket", headers=headers_a)
            expect_status(second_ticket, 429, "同用户并发 realtime ticket")
            ticket = first_ticket.json()["ticket"]
            digest = hashlib.sha256(ticket.encode()).hexdigest()
            redis_client = redis.Redis.from_url(env["REDIS_URL"], decode_responses=True)
            try:
                if redis_client.getdel(f"ws_ticket:{digest}") != f"{users[0]}:{session_id}":
                    raise RuntimeError("ticket 绑定或 GETDEL 失败")
                if redis_client.getdel(f"ws_ticket:{digest}") is not None:
                    raise RuntimeError("ticket 可以重复使用")
                redis_client.delete(f"realtime_active:{users[0]}")
            finally:
                redis_client.close()
            signed_object_path = f"{users[0]}/{session_id}/signed-expiry.wav"
            paths.add(signed_object_path)
            admin.storage.from_("recordings").upload(signed_object_path, b"permission fixture", {"content-type": "audio/wav"})
            signed = admin.storage.from_("recordings").create_signed_url(signed_object_path, 1)
            signed_url = signed["signedURL"] if isinstance(signed, dict) else signed
            time.sleep(2)
            expired = httpx.get(signed_url, timeout=20)
            if expired.status_code < 400:
                raise RuntimeError("过期签名 URL 仍可访问")
            admin.storage.from_("recordings").remove([signed_object_path])
            paths.discard(signed_object_path)
            deleted = httpx.get(signed_url, timeout=20)
            if deleted.status_code < 400:
                raise RuntimeError("删除对象后签名 URL 仍可访问")
            cancelled = api.post(f"/sessions/{session_id}/cancel", headers=headers_a, json={"reason": "exit"})
            cancelled.raise_for_status()
            if cancelled.json()["status"] != "cancelled":
                raise RuntimeError("guided 会话未进入 cancelled")
            repeated_cancel = api.post(f"/sessions/{session_id}/cancel", headers=headers_a, json={"reason": "exit"})
            if repeated_cancel.status_code != 200 or repeated_cancel.json()["status"] != "cancelled":
                raise RuntimeError("重复取消不幂等")
            expect_status(api.post(f"/responses/{response_id}/upload-url", headers=headers_a, json={"mime_type": "audio/wav"}), 409, "取消后 upload-url")
            strict_created = api.post("/sessions", headers={**headers_a, "Idempotency-Key": str(uuid4())}, json={"question_id": question_id, "mode": "guided"})
            strict_created.raise_for_status()
            strict_id = strict_created.json()["id"]
            asyncio.run(set_session_mode(env["DATABASE_URL"], strict_id, "strict"))
            interrupted = api.post(f"/sessions/{strict_id}/cancel", headers=headers_a, json={"reason": "refresh"})
            interrupted.raise_for_status()
            if interrupted.json()["status"] != "interrupted":
                raise RuntimeError("strict 刷新未进入 interrupted")
            strict_detail = api.get(f"/sessions/{strict_id}", headers=headers_a)
            if strict_detail.json()["status"] != "interrupted":
                raise RuntimeError("interrupted 未持久化")
        print("两用户 404：session / report / upload-url / realtime-ticket / recording 全部通过；匿名 401 通过")
        print("Storage：路径隔离、伪造 MIME、空文件、25 MiB+1、过期签名与删除失效通过")
        print("Realtime ticket：跨用户 404、并发 429、真实 Redis 单次 GETDEL 与绑定通过")
        print("会话取消：guided cancelled 幂等、strict refresh interrupted、取消后 upload-url 409 通过")
    finally:
        if paths:
            admin.storage.from_("recordings").remove(sorted(paths))
        for user_id in users:
            admin.auth.admin.delete_user(user_id)
        print("一次性权限夹具、存储对象与测试账号已清理")

if __name__ == "__main__":
    main()
