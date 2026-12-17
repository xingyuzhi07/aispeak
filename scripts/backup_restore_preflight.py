"""Read-only backup and restore preflight; never exports, restores, or deletes data."""
import argparse
import shutil
import subprocess
from pathlib import Path
import asyncpg
import asyncio

ROOT = Path(__file__).resolve().parents[1]
TABLES = ("questions", "practice_sessions", "responses", "recordings", "reports", "analysis_jobs", "usage_events", "knowledge_documents", "knowledge_chunks", "analytics_events")

def database_url() -> str:
    for raw in (ROOT / "backend/.env").read_text(encoding="utf-8").splitlines():
        if raw.startswith("DATABASE_URL="):
            return raw.split("=", 1)[1].strip().strip('"').strip("'")
    raise RuntimeError("DATABASE_URL 缺失")

def inspect_dump(path: Path) -> str:
    if not path.is_file() or path.stat().st_size == 0:
        raise ValueError("转储文件不存在或为空")
    with path.open("rb") as handle:
        header = handle.read(5)
    if header == b"PGDMP":
        return "custom"
    with path.open("rb") as handle:
        text = handle.read(4096)
    try:
        text.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError("无法识别转储格式") from exc
    return "plain"

def validate_restore_target(current: str, target: str) -> None:
    if not target or target == current:
        raise ValueError("恢复预检目标必须与当前数据库不同，且必须显式指定")
    if not target.startswith("aispeak_restore_"):
        raise ValueError("恢复预检目标必须使用 aispeak_restore_ 前缀")

def tool_versions() -> dict[str, str]:
    result = {}
    for tool in ("pg_dump", "pg_restore"):
        executable = shutil.which(tool)
        if not executable:
            result[tool] = "missing"
            continue
        completed = subprocess.run([executable, "--version"], capture_output=True, text=True, timeout=15, check=True)
        result[tool] = completed.stdout.strip().split()[-1]
    return result

async def main() -> None:
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("backup")
    restore = subparsers.add_parser("restore")
    restore.add_argument("--dump", type=Path, required=True)
    restore.add_argument("--target", required=True)
    args = parser.parse_args()
    tools = tool_versions()
    connection = await asyncpg.connect(database_url())
    try:
        current = await connection.fetchval("select current_database()")
        if args.command == "restore":
            validate_restore_target(current, args.target)
            dump_format = inspect_dump(args.dump)
            if dump_format == "custom":
                executable = shutil.which("pg_restore")
                if not executable:
                    raise RuntimeError("custom 转储需要 pg_restore --list，但工具缺失")
                completed = subprocess.run([executable, "--list", str(args.dump)], capture_output=True, timeout=30, check=True)
                print(f"转储目录可读：{len(completed.stdout.splitlines())} 行（内容不输出）")
            print(f"恢复预检通过：格式={dump_format}，目标隔离校验通过；未创建数据库、未恢复数据")
            return
        async with connection.transaction(readonly=True):
            counts = {}
            for table in TABLES:
                counts[table] = await connection.fetchval(f"select count(*) from public.{table}")
        print(f"备份预检通过（只读，未导出）：{counts}")
        print(f"工具状态：{tools}；正式备份仍需另行授权并加密保存")
    finally:
        await connection.close()

if __name__ == "__main__":
    asyncio.run(main())
