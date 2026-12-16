"""Apply one Supabase SQL migration in a transaction using backend/.env."""
import asyncio
from pathlib import Path
import asyncpg

ROOT = Path(__file__).resolve().parents[1]

async def main() -> None:
    import sys
    if len(sys.argv) != 2:
        raise SystemExit("用法：python scripts/apply_migration.py <migration.sql>")
    migration = ROOT / sys.argv[1]
    for raw in (ROOT / "backend/.env").read_text(encoding="utf-8").splitlines():
        if raw.startswith("DATABASE_URL="):
            url = raw.split("=", 1)[1].strip().strip('"').strip("'")
    connection = await asyncpg.connect(url)
    try:
        async with connection.transaction():
            await connection.execute(migration.read_text(encoding="utf-8"))
        print(f"migration 已执行: {migration.name}")
    finally:
        await connection.close()

if __name__ == "__main__":
    asyncio.run(main())
