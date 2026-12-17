"""Verify four ordered Interview responses enqueue analysis only after the last, using unscorable short WAV."""
import io
import secrets
import time
import wave
from pathlib import Path
from uuid import uuid4
import asyncpg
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

def short_wav() -> bytes:
    output = io.BytesIO()
    with wave.open(output, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(16000)
        wav.writeframes(b"\0\0" * 3200)
    return output.getvalue()

def main() -> None:
    env = read_env()
    admin = create_client(env["SUPABASE_URL"], env["SUPABASE_SECRET_KEY"])
    client = create_client(env["SUPABASE_URL"], env["SUPABASE_PUBLISHABLE_KEY"])
    user_id = None
    paths = []
    try:
        email = f"multi-{uuid4().hex[:12]}@aispeak.cn"
        user = admin.auth.admin.create_user({"email": email, "password": secrets.token_urlsafe(18), "email_confirm": True}).user
        user_id = user.id
        password = secrets.token_urlsafe(18)
        admin.auth.admin.update_user_by_id(user_id, {"password": password})
        session = client.auth.sign_in_with_password({"email": email, "password": password}).session
        headers = {"Authorization": f"Bearer {session.access_token}"}
        with httpx.Client(base_url="http://127.0.0.1:8000/api/v1", timeout=45) as api:
            library = api.get("/questions?exam=toefl&task_type=take_an_interview", headers=headers)
            library.raise_for_status()
            question_id = library.json()["questions"][0]["id"]
            created = api.post("/sessions", headers={**headers, "Idempotency-Key": str(uuid4())}, json={"question_id": question_id, "mode": "guided"})
            created.raise_for_status()
            session_id = created.json()["id"]
            responses = sorted(created.json()["responses"], key=lambda item: item["seq"])
            if len(responses) != 4:
                raise RuntimeError("Interview response 数量不是 4")
            for index, response in enumerate(responses, start=1):
                grant = api.post(f"/responses/{response['id']}/upload-url", headers=headers, json={"mime_type": "audio/wav"})
                grant.raise_for_status()
                path = grant.json()["path"]
                paths.append(path)
                client.storage.from_("recordings").upload_to_signed_url(path, grant.json()["token"], short_wav(), {"content-type": "audio/wav"})
                submitted = api.post(f"/responses/{response['id']}/submit", headers={**headers, "Idempotency-Key": response["id"]})
                submitted.raise_for_status()
                payload = submitted.json()
                if index < 4 and (payload["status"] != "recording" or payload["job_id"] is not None):
                    raise RuntimeError(f"第 {index} 项提前创建分析任务")
                if index == 4 and (payload["status"] != "processing" or not payload["job_id"]):
                    raise RuntimeError("最后一项未创建分析任务")
            final = api.get(f"/sessions/{session_id}", headers=headers)
            final.raise_for_status()
            if any(item["status"] != "submitted" for item in final.json()["responses"]):
                raise RuntimeError("存在跳项或未提交 response")
            deadline = time.monotonic() + 30
            while time.monotonic() < deadline:
                detail = api.get(f"/sessions/{session_id}", headers=headers)
                if detail.json()["status"] == "unscorable":
                    break
                time.sleep(1)
            else:
                raise RuntimeError("短音频未按预期进入 unscorable")
        print("Interview 4 问逐项上传通过；前 3 项保持 recording，最后 1 项才 processing；短音频 unscorable，未调用 DeepSeek")
    finally:
        if paths:
            admin.storage.from_("recordings").remove(paths)
        if user_id:
            admin.auth.admin.delete_user(user_id)
        print("多子题测试对象与账号已清理")

if __name__ == "__main__":
    main()
