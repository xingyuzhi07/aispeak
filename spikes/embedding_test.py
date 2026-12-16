"""Verify two real BGE-M3 embeddings have the required 1024 dimensions."""
from pathlib import Path
from openai import OpenAI

ROOT = Path(__file__).resolve().parents[1]

def main() -> None:
    env: dict[str, str] = {}
    path = ROOT / "backend/.env"
    if path.is_file():
        for raw in path.read_text(encoding="utf-8").splitlines():
            if raw.strip() and not raw.lstrip().startswith("#") and "=" in raw:
                key, value = raw.split("=", 1)
                env[key.strip()] = value.strip().strip('"').strip("'")
    required = ["EMBEDDING_API_KEY", "EMBEDDING_BASE_URL", "EMBEDDING_MODEL", "EMBEDDING_DIM"]
    missing = [key for key in required if not env.get(key)]
    if missing:
        raise SystemExit("缺失环境变量：" + ", ".join(missing))
    client = OpenAI(api_key=env["EMBEDDING_API_KEY"], base_url=env["EMBEDDING_BASE_URL"], timeout=20, max_retries=0)
    response = client.embeddings.create(model=env["EMBEDDING_MODEL"], input=["How can I improve my speaking?", "如何提高口语表达？"])
    expected = int(env["EMBEDDING_DIM"])
    dimensions = [len(item.embedding) for item in response.data]
    print(f"model: {env['EMBEDDING_MODEL']}")
    print(f"dimensions: {dimensions}")
    if dimensions != [expected, expected]:
        raise ValueError(f"期望 {expected} 维，实际 {dimensions}")
    print("BGE-M3 维度验证通过")

if __name__ == "__main__":
    main()
