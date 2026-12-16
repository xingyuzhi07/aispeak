"""Evaluate Recall@5 and MRR against the actual hybrid retrieval function."""
import asyncio
import json
from pathlib import Path
from app.core.config import get_settings
from app.services.rag import EmbeddingClient, RagService
import asyncpg

ROOT = Path(__file__).resolve().parents[1]

async def main() -> None:
    settings = get_settings()
    db = await asyncpg.connect(settings.database_url)
    rag = RagService(db, EmbeddingClient(settings.embedding_api_key, settings.embedding_base_url, settings.embedding_model, settings.embedding_dim))
    gold = json.loads((ROOT / "data/retrieval_gold.json").read_text(encoding="utf-8"))
    hits = 0
    reciprocal = 0.0
    try:
        for item in gold:
            rows = await rag.retrieve(query_text=item["question"], model_name=settings.embedding_model, exam=item["exam"], task_type=item["task_type"], limit=5)
            titles = [row["document_title"] for row in rows]
            expected = set(item["expected_doc_titles"])
            matched = expected.intersection(titles)
            if matched:
                hits += 1
                rank = titles.index(next(iter(matched))) + 1
                reciprocal += 1 / rank
            else:
                print(f"未命中: {item['question']} -> {titles}")
        total = len(gold)
        print(f"Recall@5: {hits / total:.1%}（{hits}/{total}）")
        print(f"MRR: {reciprocal / total:.4f}")
    finally:
        await db.close()

if __name__ == "__main__":
    asyncio.run(main())
