from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.calibration_metrics import calibration_status


def rows(count: int, raters: int = 2) -> list[dict]:
    return [
        {"exam": "ielts", "task_type": "ielts_part_2", "rater1_id": "r1", "rater2_id": f"r{index % raters + 1}"}
        for index in range(count)
    ]


def test_calibration_requires_200_samples_and_two_raters() -> None:
    assert calibration_status([]) == {}
    assert calibration_status(rows(199))["ielts"]["eligible"] is False
    assert calibration_status(rows(200, raters=1))["ielts"]["eligible"] is False
    eligible = calibration_status(rows(200))["ielts"]
    assert eligible == {"samples": 200, "raters": 2, "eligible": True}
