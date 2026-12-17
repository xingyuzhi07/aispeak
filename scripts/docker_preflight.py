"""Validate local/Docker startup prerequisites without building images or exposing secrets."""
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED_ENV = ("SUPABASE_URL", "SUPABASE_PUBLISHABLE_KEY", "SUPABASE_SECRET_KEY", "DATABASE_URL", "REDIS_URL", "MOSS_API_KEY", "DEEPSEEK_API_KEY", "EMBEDDING_API_KEY", "EMBEDDING_BASE_URL", "CORS_ORIGINS", "WHISPER_MODEL_PATH")

def check_docker_assets(root: Path = ROOT) -> list[str]:
    errors = []
    dockerfile = (root / "backend/Dockerfile").read_text(encoding="utf-8")
    compose = (root / "docker-compose.yml").read_text(encoding="utf-8")
    ignore = (root / "backend/.dockerignore").read_text(encoding="utf-8")
    for expected in ("python:3.11-slim", "ffmpeg", "uv sync --frozen --no-dev", "COPY app ./app"):
        if expected not in dockerfile:
            errors.append(f"Dockerfile 缺少 {expected}")
    for expected in ("api:", "worker:", "redis:", "env_file: ./backend/.env", "redis://redis:6379", "--appendonly"):
        if expected not in compose:
            errors.append(f"Compose 缺少 {expected}")
    if ".env" not in ignore:
        errors.append(".dockerignore 未排除 .env")
    return errors

def missing_environment(root: Path = ROOT) -> list[str]:
    path = root / "backend/.env"
    if not path.exists():
        return list(REQUIRED_ENV)
    names = {raw.split("=", 1)[0].strip() for raw in path.read_text(encoding="utf-8").splitlines() if raw.strip() and not raw.lstrip().startswith("#") and "=" in raw}
    return [name for name in REQUIRED_ENV if name not in names]

def main() -> None:
    errors = check_docker_assets()
    missing = missing_environment()
    errors.extend(f"backend/.env 缺少变量名 {name}" for name in missing)
    for path in ("frontend/package.json", "backend/uv.lock", "backend/app/main.py"):
        if not (ROOT / path).exists():
            errors.append(f"缺少 {path}")
    docker = shutil.which("docker")
    if docker:
        completed = subprocess.run([docker, "compose", "config", "--quiet"], cwd=ROOT, capture_output=True, text=True, timeout=30)
        if completed.returncode:
            errors.append("docker compose config 校验失败")
        else:
            print("docker compose config：通过")
    else:
        print("Docker：未安装；仅完成静态前检，未构建镜像")
    if errors:
        for error in errors:
            print(f"FAIL: {error}")
        raise SystemExit(1)
    print("Dockerfile/Compose/.dockerignore 静态检查：通过")
    print("本地启动变量名、lockfile 与前端入口检查：通过；未输出任何变量值")

if __name__ == "__main__":
    main()
