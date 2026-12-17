from pathlib import Path
import sys
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.backup_restore_preflight import inspect_dump, validate_restore_target


def test_dump_inspection_and_restore_target(tmp_path: Path) -> None:
    plain = tmp_path / "backup.sql"
    plain.write_text("select 1;", encoding="utf-8")
    custom = tmp_path / "backup.dump"
    custom.write_bytes(b"PGDMP-test")
    empty = tmp_path / "empty.sql"
    empty.touch()
    assert inspect_dump(plain) == "plain"
    assert inspect_dump(custom) == "custom"
    with pytest.raises(ValueError, match="不存在或为空"):
        inspect_dump(empty)
    validate_restore_target("production", "aispeak_restore_check")
    with pytest.raises(ValueError, match="不同"):
        validate_restore_target("production", "production")
    with pytest.raises(ValueError, match="前缀"):
        validate_restore_target("production", "production_copy")
