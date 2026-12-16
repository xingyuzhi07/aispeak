"""Scan tracked text for common secret shapes without printing matched values."""
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATTERNS = [re.compile(r"sb_secret_[A-Za-z0-9_-]{12,}"), re.compile(r"sk-[A-Za-z0-9_-]{20,}"), re.compile(r"postgres(?:ql)?://[^\s:]+:[^\s]+@"), re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")]

def main() -> None:
    files = subprocess.check_output(["git", "ls-files"], cwd=ROOT, text=True).splitlines()
    findings = []
    for relative in files:
        path = ROOT / relative
        if path.suffix.lower() not in {".py", ".ts", ".js", ".vue", ".json", ".md", ".toml", ".sql", ".yml", ".yaml", ".env", ".example", ".txt", ".csv", ".html", ".css"}:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for pattern in PATTERNS:
            if pattern.search(text):
                findings.append(relative)
                break
    if findings:
        print("发现需复核文件（不输出匹配内容）：")
        for relative in findings:
            print(relative)
        raise SystemExit(1)
    print("未发现常见密钥、数据库密码或私钥形状；仍需人工检查环境变量和日志。")

if __name__ == "__main__":
    main()
