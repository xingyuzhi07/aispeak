"""Print sanitized recent analysis job and report states."""
import asyncio
from pathlib import Path
import asyncpg

async def main() -> None:
    for raw in Path("backend/.env").read_text(encoding="utf-8").splitlines():
        if raw.startswith("DATABASE_URL="):
            url = raw.split("=", 1)[1].strip().strip('"').strip("'")
    connection = await asyncpg.connect(url)
    try:
        jobs = await connection.fetch("select session_id,status,attempt_count,last_error_code,updated_at from public.analysis_jobs order by updated_at desc limit 5")
        for row in jobs:
            print(dict(row))
        reports = await connection.fetch("select id,session_id,model_version,created_at from public.reports order by created_at desc limit 3")
        print(f"最近报告数: {len(reports)}")
        for row in reports:
            print(dict(row))
    finally:
        await connection.close()

if __name__ == "__main__":
    asyncio.run(main())
