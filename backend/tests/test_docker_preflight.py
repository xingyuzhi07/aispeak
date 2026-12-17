from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.docker_preflight import check_docker_assets


def test_repository_docker_assets_pass_static_preflight() -> None:
    assert check_docker_assets() == []
