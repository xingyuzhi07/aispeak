"""Verify RLS and revoked direct table access without reading business rows."""
import asyncio
import re
from pathlib import Path
import asyncpg

ROOT = Path(__file__).resolve().parents[1]
IDENTIFIER = re.compile(r"^[a-z_][a-z0-9_]*$")

def database_url() -> str:
    for raw in (ROOT / "backend/.env").read_text(encoding="utf-8").splitlines():
        if raw.startswith("DATABASE_URL="):
            return raw.split("=", 1)[1].strip().strip('"').strip("'")
    raise RuntimeError("DATABASE_URL 缺失")

async def expect_denied(connection: asyncpg.Connection, role: str, sql: str) -> None:
    try:
        async with connection.transaction():
            await connection.execute(f"set role {role}")
            await connection.execute(sql)
    except (asyncpg.InsufficientPrivilegeError, asyncpg.UndefinedTableError):
        return
    raise RuntimeError(f"{role} 未被拒绝：{sql.split()[0]}")

async def main() -> None:
    connection = await asyncpg.connect(database_url())
    try:
        tables = await connection.fetch("select tablename from pg_tables where schemaname='public' and rowsecurity=true order by tablename")
        if not tables:
            raise RuntimeError("未找到启用 RLS 的业务表")
        for row in tables:
            table = row["tablename"]
            if not IDENTIFIER.fullmatch(table):
                raise RuntimeError("异常表名")
            for role in ("anon", "authenticated"):
                await expect_denied(connection, role, f"select 1 from public.{table} limit 1")
        for role in ("anon", "authenticated"):
            await expect_denied(connection, role, "insert into public.practice_sessions (user_id,question_id,mode,rules_snapshot,rubric_version,prompt_version,idempotency_key) values (gen_random_uuid(),gen_random_uuid(),'guided','{}','x','x','0123456789')")
        definer = await connection.fetchval("select count(*) from pg_proc p join pg_namespace n on n.oid=p.pronamespace where n.nspname='public' and p.prosecdef")
        if definer:
            raise RuntimeError(f"发现 {definer} 个 public SECURITY DEFINER")
        bucket = await connection.fetchrow("select public,file_size_limit,allowed_mime_types from storage.buckets where id='recordings'")
        if bucket is None or bucket["public"] or bucket["file_size_limit"] != 26214400:
            raise RuntimeError("recordings 私有桶或大小限制不符合预期")
        print(f"RLS 直读/写入拒绝：{len(tables)} 表 × anon/authenticated；public SECURITY DEFINER=0")
        print("recordings：私有桶，25 MiB 上限验证通过")
    finally:
        await connection.close()

if __name__ == "__main__":
    asyncio.run(main())
