"""Print only whether required local environment values are present."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = {
    "backend/.env": [
        "ENVIRONMENT", "SUPABASE_URL", "SUPABASE_PUBLISHABLE_KEY", "SUPABASE_SECRET_KEY",
        "DATABASE_URL", "REDIS_URL", "MOSS_API_KEY", "MOSS_WS_URL", "MOSS_MODEL",
        "DEEPSEEK_API_KEY", "DEEPSEEK_BASE_URL", "DEEPSEEK_MODEL", "EMBEDDING_API_KEY",
        "EMBEDDING_BASE_URL", "EMBEDDING_MODEL", "EMBEDDING_DIM", "CORS_ORIGINS",
    ],
    "frontend/.env": ["VITE_SUPABASE_URL", "VITE_SUPABASE_PUBLISHABLE_KEY", "VITE_API_URL"],
}

def read_values(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.is_file():
        return values
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            values[key.strip()] = value.strip().strip('"').strip("'")
    return values

def is_present(value: str | None) -> bool:
    return bool(value and value.strip()) and "your-project.supabase.co" not in value

def main() -> int:
    missing = 0
    for relative, keys in REQUIRED.items():
        path = ROOT / relative
        print(f"{relative}: {'已设置' if path.is_file() else '缺失'}")
        values = read_values(path)
        for key in keys:
            present = is_present(values.get(key))
            missing += not present
            print(f"  {key}: {'已设置' if present else '缺失'}")
    print(f"检查结果：{'全部已设置' if not missing else f'缺失 {missing} 项'}")
    return 1 if missing else 0

if __name__ == "__main__":
    raise SystemExit(main())
