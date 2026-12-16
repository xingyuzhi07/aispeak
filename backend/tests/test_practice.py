import pytest
from app.api.v1.sessions import build_rules_snapshot
from app.services.storage import extension_for, normalize_mime

def test_rules_snapshot_uses_server_item_timings() -> None:
    question = {"exam": "ielts", "task_type": "ielts_part_2", "rubric_version": "ielts_speaking_v1"}
    items = [{"seq": 1, "prompt_text": "Prompt", "prompt_audio_path": "prompt.wav", "prep_seconds": 60, "speak_seconds": 120}]
    snapshot = build_rules_snapshot(question, items, "strict")
    assert snapshot["items"][0]["prep_seconds"] == 60
    assert snapshot["items"][0]["speak_seconds"] == 120
    assert snapshot["mode"] == "strict"
    assert snapshot["prompt_version"] == "practice_v1"

def test_mime_normalization_and_extension_whitelist() -> None:
    assert normalize_mime("audio/webm;codecs=opus") == "audio/webm"
    assert extension_for("audio/wav") == "wav"
    with pytest.raises(ValueError):
        extension_for("text/plain")
