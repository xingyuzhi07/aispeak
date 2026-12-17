"""Real Supabase sign-up/login and /me smoke with a disposable test user."""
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
    client = create_client(env["SUPABASE_URL"], env["SUPABASE_PUBLISHABLE_KEY"])
    admin = create_client(env["SUPABASE_URL"], env["SUPABASE_SECRET_KEY"])
    email = f"m1-smoke-{uuid4().hex[:12]}@aispeak.cn"
    password = secrets.token_urlsafe(18)
    user_id = None
    try:
        result = admin.auth.admin.create_user({"email": email, "password": password, "email_confirm": True, "user_metadata": {"nickname": "M1 Smoke"}})
        user_id = result.user.id
        session = client.auth.sign_in_with_password({"email": email, "password": password}).session
        if session is None:
            raise RuntimeError("注册后未获得会话，请检查 Email provider 与邮箱确认设置")
        print("已确认测试用户创建与登录: 已设置")
        headers = {"Authorization": f"Bearer {session.access_token}"}
        with httpx.Client(base_url="http://127.0.0.1:8000/api/v1", timeout=15) as api:
            created = api.get("/me", headers=headers)
            created.raise_for_status()
            if created.json()["id"] != user_id:
                raise RuntimeError("/me 用户身份不一致")
            updated = api.patch("/me", headers=headers, json={"nickname": "M1 验证", "target_exam": "toefl", "target_band": 5.0})
            updated.raise_for_status()
            if updated.json()["nickname"] != "M1 验证" or updated.json()["target_exam"] != "toefl":
                raise RuntimeError("/me PATCH 回显不一致")
            print("GET/PATCH /me: 已设置（身份与目标回显一致）")
            library = api.get("/questions", headers=headers)
            library.raise_for_status()
            payload = library.json()["questions"]
            if len(payload) != 10 or any("reference_answer" in question for question in payload):
                raise RuntimeError("题库 published 数量或范文脱敏不符合预期")
            if any(not question["items"] for question in payload):
                raise RuntimeError("题库子题缺失")
            print("GET /questions: 已设置（10 套 published，子题完整，范文未返回）")
            paginated_ids = set()
            cursor = None
            while True:
                query = "limit=2" + (f"&cursor={cursor}" if cursor else "")
                page = api.get(f"/questions?{query}", headers=headers)
                page.raise_for_status()
                payload = page.json()
                for question in payload["questions"]:
                    if question["id"] in paginated_ids:
                        raise RuntimeError("分页出现重复题目 ID")
                    paginated_ids.add(question["id"])
                cursor = payload["next_cursor"]
                if not cursor:
                    break
            if len(paginated_ids) != 10:
                raise RuntimeError("分页去重后题目数量不是 10")
            print("GET /questions?limit=2: 已设置（5 页游标读取，10 个唯一 ID）")
    finally:
        if user_id:
            admin.auth.admin.delete_user(user_id)
            print("一次性测试用户: 已清理")

if __name__ == "__main__":
    main()
