"""Summarize real per-session usage and price only fully confirmed rates."""
import asyncio
import csv
import json
from decimal import Decimal
from pathlib import Path
import asyncpg

ROOT = Path(__file__).resolve().parents[1]

def load_rates(path: Path) -> dict:
    rates = {}
    if not path.exists():
        return rates
    with path.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            values = [row[field].strip() for field in ("unit_price", "currency", "source", "confirmed_by")]
            if not any(values):
                continue
            if not all(values):
                raise ValueError(f"单价行未完整确认：{row['provider']} / {row['event_type']} / {row['unit']}")
            rates[(row["provider"], row["event_type"], row["unit"])] = {
                "price": Decimal(row["unit_price"]), "currency": row["currency"], "source": row["source"],
            }
    return rates

def price_usage(provider: str, event_type: str, unit: str, quantity, rates: dict):
    rate = rates.get((provider, event_type, unit))
    if rate is None:
        return None
    return Decimal(str(quantity)) * rate["price"], rate["currency"], rate["source"]

def database_url() -> str:
    for raw in (ROOT / "backend/.env").read_text(encoding="utf-8").splitlines():
        if raw.startswith("DATABASE_URL="):
            return raw.split("=", 1)[1].strip().strip('"').strip("'")
    raise RuntimeError("DATABASE_URL 缺失")

def print_usage(row: dict, provider: str, event_type: str, unit: str, quantity, rates: dict) -> None:
    priced = price_usage(provider, event_type, unit, quantity, rates)
    if priced is None:
        print(f"  {provider}/{event_type}: {quantity} {unit}；单价未确认，不估算金额")
    else:
        amount, currency, source = priced
        print(f"  {provider}/{event_type}: {quantity} {unit}；成本={amount} {currency}（来源={source}）")

async def main() -> None:
    rates = load_rates(ROOT / "docs/cost_rates_template.csv")
    connection = await asyncpg.connect(database_url())
    try:
        rows = await connection.fetch(
            """select session_id,provider,event_type,quantity,unit,provider_usage
               from public.usage_events where session_id is not null order by session_id,created_at"""
        )
        if not rows:
            print("当前没有 retained session usage；不会伪造历史成本。")
        for row in rows:
            provider_usage = row["provider_usage"] if isinstance(row["provider_usage"], dict) else json.loads(row["provider_usage"])
            print(f"session={row['session_id']}")
            if row["provider"] == "deepseek" and row["event_type"] == "analysis":
                print_usage(row, "deepseek", "analysis", "input_tokens", provider_usage.get("input_tokens", 0), rates)
                print_usage(row, "deepseek", "analysis", "output_tokens", provider_usage.get("output_tokens", 0), rates)
            else:
                print_usage(row, row["provider"], row["event_type"], row["unit"], row["quantity"], rates)
        print("单次闭环金额仅在全部组成单价经审核后计算；Storage/带宽/Redis/计算分摊未确认前不输出总成本或毛利。")
    finally:
        await connection.close()

if __name__ == "__main__":
    asyncio.run(main())
