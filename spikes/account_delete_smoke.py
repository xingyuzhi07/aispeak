"""Verify auditable deletion of one disposable account and its recording only."""
import secrets
import json
from pathlib import Path
from uuid import uuid4
import asyncpg
import asyncio
import httpx
from supabase import create_client

ROOT = Path(__file__).resolve().parents[1]

def read_env() -> dict[str, str]:
    values = {}
    for raw in (ROOT / "backend/.env").read_text(encoding="utf-8").splitlines():
        if raw.strip() and not raw.lstrip().startswith("#") and "=" in raw:
            key, value = raw.split("=", 1)
            values[key.strip()] = value.strip().strip('"').strip("'")
    return values

async def audit_row(database_url: str, target_id: str) -> dict:
    connection = await asyncpg.connect(database_url)
    try:
        row = await connection.fetchrow("select admin_id,action,target_type,detail from public.admin_audit_logs where target_id=$1 order by id desc limit 1", target_id)
        if row is None:
            raise RuntimeError("账号删除审计不存在")
        result = dict(row)
        if isinstance(result["detail"], str):
            result["detail"] = json.loads(result["detail"])
        return result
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
        email = f"delete-{uuid4().hex[:12]}@aispeak.cn"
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
            signed = admin.storage.from_("recordings").create_signed_url(path, 3600)
            signed_url = signed["signedURL"] if isinstance(signed, dict) else signed
            deleted_response = api.request("DELETE", "/me", headers=headers, json={"confirmation": "DELETE_MY_ACCOUNT"})
            deleted_response.raise_for_status()
            if deleted_response.json()["status"] != "deleted" or not deleted_response.json()["audit_id"]:
                raise RuntimeError("删除响应或 audit_id 不符合预期")
            deleted = True
            if api.get("/me", headers=headers).status_code != 401:
                raise RuntimeError("删除后 token 仍可使用")
            audit = asyncio.run(audit_row(env["DATABASE_URL"], user_id))
            if audit["admin_id"] is not None or audit["action"] != "account_deletion_requested" or audit["detail"].get("status") != "deleted":
                raise RuntimeError(f"审计状态不正确：{audit}")
            if httpx.get(signed_url, timeout=20).status_code < 400:
                raise RuntimeError("删除账号后录音签名 URL 仍有效")
        print("一次性账号删除通过：202/audit_id、token 401、admin_id=NULL、审计 deleted、录音签名失效")
    finally:
        if path and not deleted:
            admin.storage.from_("recordings").remove([path])
        if user_id and not deleted:
            admin.auth.admin.delete_user(user_id)
        print("一次性删除测试清理完成")

if __name__ == "__main__":
    main()
