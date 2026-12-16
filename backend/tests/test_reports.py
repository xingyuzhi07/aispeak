from datetime import datetime
from decimal import Decimal
from uuid import uuid4
import pytest
from app.api.v1.reports import FeedbackCreate, report_payload

def test_report_payload_keeps_practice_disclaimer_and_json_shape() -> None:
    now = datetime.now()
    row = {
        "id": uuid4(), "session_id": uuid4(), "schema_version": "report.v1", "scope": "single_response",
        "raw_score_estimate": Decimal("4.0"), "section_band_estimate": None, "confidence": "medium",
        "metrics": '{"wpm":120}', "dimensions": "[]", "strengths": "[]", "improvements": "[]", "citations": "[]",
        "unassessed_dimensions": ["phoneme_accuracy"], "prompt_version": "practice_v1", "rubric_version": "toefl_speaking_2026_v1",
        "model_id": "deepseek-flash", "model_version": "deepseek-flash", "created_at": now,
    }
    result = report_payload(row)
    assert result["raw_score_estimate"] == 4.0
    assert result["section_band_estimate"] is None
    assert result["metrics"] == {"wpm": 120}
    assert result["disclaimer"] == "AI 练习反馈，非官方成绩。"

def test_feedback_validation() -> None:
    with pytest.raises(Exception):
        FeedbackCreate(rating=6)
    with pytest.raises(Exception):
        FeedbackCreate(rating=5, extra="role")
    assert FeedbackCreate(rating=5, comment="有用").rating == 5
