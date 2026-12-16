"""Ingest licensed Markdown knowledge with one Embedding call per document."""
import argparse
import asyncio
import hashlib
import json
from pathlib import Path
import asyncpg
import yaml
from openai import AsyncOpenAI

ROOT = Path(__file__).resolve().parents[1]

def read_env() -> dict[str, str]:
    values: dict[str, str] = {}
    for raw in (ROOT / "backend/.env").read_text(encoding="utf-8").splitlines():
        if raw.strip() and not raw.lstrip().startswith("#") and "=" in raw:
            key, value = raw.split("=", 1)
            values[key.strip()] = value.strip().strip('"').strip("'")
    return values

def parse_document(path: Path) -> tuple[dict, list[dict]]:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        raise ValueError(f"{path}: 缺少 front-matter")
    _, front, body = text.split("---", 2)
    metadata = yaml.safe_load(front)
    for key in ["title", "source_url", "license", "rubric_version", "effective_from"]:
        if key not in metadata:
            raise ValueError(f"{path}: front-matter 缺少 {key}")
    chunks = []
    for index, section in enumerate(body.split("\n## ")[1:], start=1):
        heading, content = section.split("\n", 1)
        chunk_text = "## " + heading.strip() + "\n" + content.strip()
        chunks.append({"index": index, "heading": heading.strip(), "content": chunk_text})
    if not chunks:
        raise ValueError(f"{path}: 没有可按二级标题分块的内容")
    return metadata, chunks

def collect_documents(only: str | None) -> list[Path]:
    paths = sorted((ROOT / "knowledge").glob("**/*.md"))
    paths = [path for path in paths if "_raw" not in path.parts and "_templates" not in path.parts]
    if only:
        paths = [path for path in paths if str(path.relative_to(ROOT)).replace("\\", "/") == only]
        if not paths:
            raise ValueError(f"找不到指定文档：{only}")
    return paths

async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", help="仅处理 knowledge/ 下的一个相对路径")
    parser.add_argument("--dry-run", action="store_true", help="只检查文档与分块，不调用 API 或数据库")
    parser.add_argument("--batch", action="store_true", help="将全部待入库分块合并为一次 Embedding 请求")
    args = parser.parse_args()
    paths = collect_documents(args.only)
    parsed = [(path, *parse_document(path)) for path in paths]
    chunk_count = sum(len(chunks) for _, _, chunks in parsed)
    print(f"文档: {len(paths)}；分块: {chunk_count}")
    if args.dry_run:
        for path, _, chunks in parsed:
            print(f"{path.relative_to(ROOT)}: {len(chunks)} 块")
        return
    env = read_env()
    required = ["DATABASE_URL", "EMBEDDING_API_KEY", "EMBEDDING_BASE_URL", "EMBEDDING_MODEL", "EMBEDDING_DIM"]
    missing = [key for key in required if not env.get(key)]
    if missing:
        raise SystemExit("缺失环境变量：" + ", ".join(missing))
    client = AsyncOpenAI(api_key=env["EMBEDDING_API_KEY"], base_url=env["EMBEDDING_BASE_URL"], timeout=30, max_retries=0)
    connection = await asyncpg.connect(env["DATABASE_URL"])
    inserted = skipped = 0
    try:
        pending = []
        for path, metadata, chunks in parsed:
            checksum = hashlib.sha256(path.read_bytes()).hexdigest()
            existing = await connection.fetchval(
                "select id from public.knowledge_documents where checksum=$1 and rubric_version is not distinct from $2",
                checksum, metadata["rubric_version"],
            )
            if existing:
                skipped += 1
            else:
                pending.append((path, metadata, chunks, checksum))
        if args.batch and pending:
            texts = [chunk["content"] for _, _, chunks, _ in pending for chunk in chunks]
            response = await client.embeddings.create(model=env["EMBEDDING_MODEL"], input=texts)
            embeddings = iter(response.data)
            pending = [(path, metadata, chunks, checksum, [next(embeddings) for _ in chunks]) for path, metadata, chunks, checksum in pending]
        elif not args.batch:
            responses = []
            for path, metadata, chunks, checksum in pending:
                response = await client.embeddings.create(model=env["EMBEDDING_MODEL"], input=[chunk["content"] for chunk in chunks])
                responses.append((path, metadata, chunks, checksum, list(response.data)))
            pending = responses
        expected = int(env["EMBEDDING_DIM"])
        for path, metadata, chunks, checksum, embeddings in pending:
            if len(embeddings) != len(chunks) or any(len(item.embedding) != expected for item in embeddings):
                raise RuntimeError(f"{path}: 向量数量或维度不符合 {expected}")
            async with connection.transaction():
                document_id = await connection.fetchval(
                    """insert into public.knowledge_documents (
                         title, source_url, license, exam, task_type, rubric_version, checksum, effective_from
                       ) values ($1,$2,$3,$4,$5,$6,$7,$8) returning id""",
                    str(metadata["title"]), str(metadata["source_url"]), str(metadata["license"]),
                    metadata.get("exam"), metadata.get("task_type"), metadata["rubric_version"], checksum, metadata["effective_from"],
                )
                for chunk, embedding in zip(chunks, embeddings, strict=True):
                    content_hash = hashlib.sha256((env["EMBEDDING_MODEL"] + chunk["content"]).encode()).hexdigest()
                    vector = "[" + ",".join(f"{value:.8f}" for value in embedding.embedding) + "]"
                    await connection.execute(
                        """insert into public.knowledge_chunks (
                             document_id, chunk_index, content, metadata, content_hash, embedding_model, embedding
                           ) values ($1,$2,$3,$4::jsonb,$5,$6,$7::extensions.vector)""",
                        document_id, chunk["index"], chunk["content"],
                        json.dumps({"heading": chunk["heading"], "path": str(path.relative_to(ROOT))}, ensure_ascii=False),
                        content_hash, env["EMBEDDING_MODEL"], vector,
                    )
            inserted += 1
            print(f"已入库: {path.relative_to(ROOT)}（{len(chunks)} 块）")
    finally:
        await connection.close()
    print(f"完成：文档写入 {inserted}，跳过重复 {skipped}，分块总计 {chunk_count}")

if __name__ == "__main__":
    asyncio.run(main())
