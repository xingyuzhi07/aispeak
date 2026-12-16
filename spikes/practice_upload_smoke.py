"""Real create/upload/submit smoke with disposable users and WAV only."""
import secrets
from pathlib import Path
from uuid import uuid4
import httpx
from supabase import create_client

ROOT = Path(__file__).resolve().parents[1]

def read_env() -> dict[str, str]:
    values: dict[str, str] = {}
    for raw in (ROOT / "backend/.env").read_text(encoding="utf-8").splitlines():
        if raw.strip() and not raw.lstrip().startswith("#") and "=" in raw:
            key, value = raw.split("=", 1)
            values[key.strip()] = value.strip().strip('"').strip("'")
    return values

def main() -> None:
    env = read_env()
    admin = create_client(env["SUPABASE_URL"], env["SUPABASE_SECRET_KEY"])
    client = create_client(env["SUPABASE_URL"], env["SUPABASE_PUBLISHABLE_KEY"])
    users: list[str] = []
    path = ""
    try:
        tokens = []
        for label in ["a", "b"]:
            email = f"m2-upload-{label}-{uuid4().hex[:10]}@aispeak.cn"
            password = secrets.token_urlsafe(18)
            user = admin.auth.admin.create_user({"email": email, "password": password, "email_confirm": True}).user
            users.append(user.id)
            session = client.auth.sign_in_with_password({"email": email, "password": password}).session
            tokens.append(session.access_token)
        headers_a = {"Authorization": f"Bearer {tokens[0]}"}
        headers_b = {"Authorization": f"Bearer {tokens[1]}"}
        with httpx.Client(base_url="http://127.0.0.1:8000/api/v1", timeout=45) as api:
            library = api.get("/questions?exam=toefl&task_type=take_an_interview", headers=headers_a)
            library.raise_for_status()
            question_id = library.json()["questions"][0]["id"]
            key = str(uuid4())
            created = api.post("/sessions", headers={**headers_a, "Idempotency-Key": key}, json={"question_id": question_id, "mode": "guided"})
            created.raise_for_status()
            session_id = created.json()["id"]
            repeated = api.post("/sessions", headers={**headers_a, "Idempotency-Key": key}, json={"question_id": question_id, "mode": "guided"})
            if repeated.status_code != 200 or repeated.json()["id"] != session_id:
                raise RuntimeError("创建会话幂等失败")
            print("创建会话与幂等: 已设置")
            response_id = created.json()["responses"][0]["id"]
            grant = api.post(f"/responses/{response_id}/upload-url", headers=headers_a, json={"mime_type": "audio/wav"})
            grant.raise_for_status()
            path = grant.json()["path"]
            token = grant.json()["token"]
            try:
                client.storage.from_("recordings").upload_to_signed_url(path, token, (ROOT / "spikes/input_16k.wav").read_bytes(), {"content-type": "audio/wav"})
            except Exception as exc:
                raise RuntimeError(f"SDK signed upload 失败：{type(exc).__name__}") from None
            print("signed upload 实际 WAV 上传: 已设置")
            print("signed upload 实际 WAV 上传: 已设置")
            submitted = api.post(f"/responses/{response_id}/submit", headers={**headers_a, "Idempotency-Key": response_id})
            submitted.raise_for_status()
            job_id = submitted.json()["job_id"]
            repeated_submit = api.post(f"/responses/{response_id}/submit", headers={**headers_a, "Idempotency-Key": response_id})
            if repeated_submit.status_code != 202 or repeated_submit.json()["job_id"] != job_id:
                raise RuntimeError("submit 幂等失败")
            detail = api.get(f"/sessions/{session_id}", headers=headers_a)
            detail.raise_for_status()
            if detail.json()["status"] != "processing" or detail.json()["responses"][0]["status"] != "submitted":
                raise RuntimeError("submit 状态机不一致")
            forbidden = api.get(f"/sessions/{session_id}", headers=headers_b)
            if forbidden.status_code != 404:
                raise RuntimeError("跨用户会话访问未被拒绝")
            print("submit/job/跨用户拒绝: 已设置（仍为 processing，未宣称分析完成）")
    finally:
        if path:
            admin.storage.from_("recordings").remove([path])
            print("测试音频对象: 已清理")
        for user_id in users:
            admin.auth.admin.delete_user(user_id)
        print("一次性测试用户: 已清理")

if __name__ == "__main__":
    main()
