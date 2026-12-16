"""Check Supabase JWKS, database extensions and a signed-upload grant safely."""
import os
from pathlib import Path
from uuid import uuid4
import asyncpg
import httpx
from supabase import create_client

ROOT = Path(__file__).resolve().parents[1]

def read_env() -> dict[str, str]:
    values: dict[str, str] = {}
    path = ROOT / "backend/.env"
    if path.is_file():
        for raw in path.read_text(encoding="utf-8").splitlines():
            if raw.strip() and not raw.lstrip().startswith("#") and "=" in raw:
                key, value = raw.split("=", 1)
                values[key.strip()] = value.strip().strip('"').strip("'")
    return values

async def main() -> None:
    env = read_env()
    required = ["SUPABASE_URL", "SUPABASE_SECRET_KEY", "DATABASE_URL"]
    missing = [key for key in required if not env.get(key)]
    if missing:
        raise SystemExit("缺失环境变量：" + ", ".join(missing))
    base_url = env["SUPABASE_URL"].rstrip("/")
    if base_url.endswith("/rest/v1"):
        base_url = base_url[:-len("/rest/v1")]
    async with httpx.AsyncClient(timeout=20) as http:
        response = await http.get(f"{base_url}/auth/v1/.well-known/jwks.json")
        response.raise_for_status()
        keys = response.json().get("keys", [])
        if not keys:
            raise ValueError("JWKS 没有非对称公钥，请检查 Auth Signing Keys")
        print(f"JWKS: 已设置（{len(keys)} 个公钥）")
    connection = await asyncpg.connect(env["DATABASE_URL"])
    try:
        rows = await connection.fetch("select extname from pg_extension where extname = any($1::text[])", ["vector", "pg_trgm"])
        extensions = {row["extname"] for row in rows}
        print("数据库连接: 已设置")
        print(f"扩展: vector={'已设置' if 'vector' in extensions else '缺失'}, pg_trgm={'已设置' if 'pg_trgm' in extensions else '缺失'}")
        if extensions != {"vector", "pg_trgm"}:
            raise ValueError("数据库扩展未全部启用")
    finally:
        await connection.close()
    client = create_client(base_url, env["SUPABASE_SECRET_KEY"])
    buckets = client.storage.list_buckets()
    bucket = next((item for item in buckets if (item.get("id") if isinstance(item, dict) else item.id) == "recordings"), None)
    if bucket is None:
        raise ValueError("私有 recordings bucket 不存在")
    public = bucket.get("public") if isinstance(bucket, dict) else getattr(bucket, "public", None)
    if public:
        raise ValueError("recordings 必须是私有 bucket")
    print("recordings 私有 bucket: 已设置")
    if os.getenv("M0_RUN_SIGNED_UPLOAD") == "1":
        path = f"00000000-0000-0000-0000-000000000000/00000000-0000-0000-0000-000000000000/{uuid4()}.webm"
        grant = client.storage.from_("recordings").create_signed_upload_url(path)
        if not grant.get("token"):
            raise ValueError("signed upload 未返回 token")
        print("signed upload grant: 已设置（token 未打印，未上传文件）")
    else:
        print("signed upload grant: 未执行（完整验证时设置 M0_RUN_SIGNED_UPLOAD=1）")

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
