"""Real upload -> ASR -> RAG -> DeepSeek -> report -> retry smoke."""
import asyncio
import re
import secrets
from pathlib import Path
from uuid import uuid4
import asyncpg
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

async def main() -> None:
    env = read_env()
    admin = create_client(env["SUPABASE_URL"], env["SUPABASE_SECRET_KEY"])
    client = create_client(env["SUPABASE_URL"], env["SUPABASE_PUBLISHABLE_KEY"])
    user_id = ""
    path = ""
    try:
        email = f"m2-analysis-{uuid4().hex[:10]}@aispeak.cn"
        password = secrets.token_urlsafe(18)
        user = admin.auth.admin.create_user({"email": email, "password": password, "email_confirm": True}).user
        user_id = user.id
        session = client.auth.sign_in_with_password({"email": email, "password": password}).session
        headers = {"Authorization": f"Bearer {session.access_token}"}
        async with httpx.AsyncClient(base_url="http://127.0.0.1:8000/api/v1", timeout=60) as api:
            library = await api.get("/questions?exam=ielts&task_type=ielts_part_1", headers=headers)
            library.raise_for_status()
            question_id = library.json()["questions"][0]["id"]
            created = await api.post("/sessions", headers={**headers, "Idempotency-Key": str(uuid4())}, json={"question_id": question_id, "mode": "guided"})
            created.raise_for_status()
            session_id = created.json()["id"]
            response_id = created.json()["responses"][0]["id"]
            grant = await api.post(f"/responses/{response_id}/upload-url", headers=headers, json={"mime_type": "audio/wav"})
            grant.raise_for_status()
            path = grant.json()["path"]
            client.storage.from_("recordings").upload_to_signed_url(path, grant.json()["token"], (ROOT / "spikes/input_16k.wav").read_bytes(), {"content-type": "audio/wav"})
            submitted = await api.post(f"/responses/{response_id}/submit", headers={**headers, "Idempotency-Key": response_id})
            submitted.raise_for_status()
            print("上传与提交: 已设置")
            report_id = None
            for _ in range(36):
                detail = await api.get(f"/sessions/{session_id}", headers=headers)
                detail.raise_for_status()
                payload = detail.json()
                if payload["status"] == "completed" and payload["report"]:
                    report_id = payload["report"]["id"]
                    break
                if payload["status"] in {"failed", "unscorable", "cancelled"}:
                    raise RuntimeError(f"分析未成功：{payload['status']} / {payload.get('failure_code')}")
                await asyncio.sleep(5)
            if not report_id:
                raise RuntimeError("分析超时仍未完成")
            report_response = await api.get(f"/reports/{report_id}", headers=headers)
            report_response.raise_for_status()
            report = report_response.json()
            if report["section_band_estimate"] is not None or not report["improvements"]:
                raise RuntimeError("报告分制或改进项不合法")
            if not report["disclaimer"].startswith("AI 练习反馈"):
                raise RuntimeError("免责声明缺失")
            transcript = re.sub(r"\s+", " ", payload["responses"][0]["transcript"]).strip()
            citation_ids = {item["id"] for item in report["citations"]}
            for item in [*report["strengths"], *report["improvements"]]:
                evidence = re.sub(r"\s+", " ", item["evidence"]).strip()
                if evidence not in transcript:
                    raise RuntimeError("报告 evidence 不是转写连续子串")
                if not set(item.get("citation_ids", [])).issubset(citation_ids):
                    raise RuntimeError("报告引用超出检索白名单")
            if len(report["strengths"]) != 1:
                raise RuntimeError("报告亮点数量不是 1")
            usage_connection = await asyncpg.connect(env["DATABASE_URL"])
            try:
                usage = await usage_connection.fetchrow("select provider_usage from public.usage_events where session_id=$1 order by id desc limit 1", session_id)
                print(f"真实报告: 已设置（model={report['model_version']}；improvements={len(report['improvements'])}；citations={len(report['citations'])}；usage={usage['provider_usage']}）")
            finally:
                await usage_connection.close()
            retry = await api.post(f"/sessions/{session_id}/retry", headers={**headers, "Idempotency-Key": str(uuid4())})
            retry.raise_for_status()
            if retry.json()["retry_of_session_id"] != session_id:
                raise RuntimeError("复练链不正确")
            print("复练不覆盖旧报告: 已设置")
            recording_id = payload["responses"][0]["recording_id"]
            deleted = await api.delete(f"/recordings/{recording_id}", headers=headers)
            if deleted.status_code != 204:
                raise RuntimeError(f"录音删除失败：{deleted.status_code}")
            retained = await api.get(f"/reports/{report_id}", headers=headers)
            if retained.status_code != 200:
                raise RuntimeError("删除录音后文本报告不可访问")
            print("删除录音且保留文本报告: 已设置")
    finally:
        if path:
            try:
                admin.storage.from_("recordings").remove([path])
            except Exception as exc:
                print(f"测试对象清理超时: {type(exc).__name__}")
        if user_id:
            try:
                admin.auth.admin.delete_user(user_id)
                print("测试用户与关联会话: 已清理")
            except Exception as exc:
                print(f"测试用户清理超时: {type(exc).__name__}（需后续按 ID 清理）")

if __name__ == "__main__":
    asyncio.run(main())
