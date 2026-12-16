"""Query the hybrid knowledge function and print only public source metadata."""
import argparse
import asyncio
from pathlib import Path
import asyncpg
from openai import AsyncOpenAI

ROOT = Path(__file__).resolve().parents[1]

def read_env() -> dict[str, str]:
    values: dict[str, str] = {}
    for raw in (ROOT / "backend/.env").read_text(encoding="utf-8").splitlines():
        if raw.strip() and not raw.lstrip().startswith("#") and "=" in raw:
            key, value = raw.split("=", 1)
            values[key.strip()] = value.strip().strip('"').strip("'")
    return values

async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--exam", required=True)
    parser.add_argument("--task", required=True)
    parser.add_argument("--q", required=True)
    args = parser.parse_args()
    env = read_env()
    client = AsyncOpenAI(api_key=env["EMBEDDING_API_KEY"], base_url=env["EMBEDDING_BASE_URL"], timeout=20, max_retries=0)
    response = await client.embeddings.create(model=env["EMBEDDING_MODEL"], input=args.q)
    vector_values = response.data[0].embedding
    if len(vector_values) != int(env["EMBEDDING_DIM"]):
        raise RuntimeError("查询向量维度错误")
    vector = "[" + ",".join(f"{value:.8f}" for value in vector_values) + "]"
    connection = await asyncpg.connect(env["DATABASE_URL"])
    try:
        rows = await connection.fetch(
            "select * from public.match_knowledge_chunks($1,$2::extensions.vector,$3,$4,$5,6)",
            args.q, vector, env["EMBEDDING_MODEL"], args.exam, args.task,
        )
        print(f"返回 {len(rows)} 条")
        for row in rows:
            print(f"{row['document_title']} | score={row['score']:.5f} | {row['source_url']}")
            print(row["content"][:80].replace("\n", " "))
    finally:
        await connection.close()

if __name__ == "__main__":
    asyncio.run(main())
