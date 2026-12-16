"""Summarize real provider usage without inventing monetary prices."""
import asyncio
from pathlib import Path
import asyncpg

async def main() -> None:
    for raw in Path("backend/.env").read_text(encoding="utf-8").splitlines():
        if raw.startswith("DATABASE_URL="):
            url = raw.split("=", 1)[1].strip().strip('"').strip("'")
    connection = await asyncpg.connect(url)
    try:
        rows = await connection.fetch(
            """select provider,event_type,unit,count(*) as events,sum(quantity) as quantity
               from public.usage_events group by provider,event_type,unit order by provider,event_type,unit"""
        )
        if not rows:
            print("当前没有 retained usage_events；测试用户级联删除后不会伪造历史成本。")
        for row in rows:
            print(f"{row['provider']} / {row['event_type']} / {row['unit']}: events={row['events']}, quantity={row['quantity']}")
        print("金额：未设置经审核单价，不估算成本或毛利；请按真实账单补录 cost/currency。")
    finally:
        await connection.close()

if __name__ == "__main__":
    asyncio.run(main())
