import pytest
from app.api.v1.sessions import build_rules_snapshot
from app.services.storage import extension_for, normalize_mime
from app.workers.analysis import reconcile_queued_jobs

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

@pytest.mark.asyncio
async def test_reconcile_uses_new_arq_id_for_each_attempt(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakeDb:
        async def fetch(self, query: str):
            return [{"id": "job-1", "session_id": "session-1", "attempt_count": 2}]

        async def close(self):
            return None

    class FakeArq:
        def __init__(self):
            self.calls = []

        async def enqueue_job(self, *args, **kwargs):
            self.calls.append((args, kwargs))

    arq = FakeArq()

    async def fake_connect(_url: str):
        return FakeDb()

    monkeypatch.setattr("app.workers.analysis.asyncpg.connect", fake_connect)
    await reconcile_queued_jobs({"arq": arq})
    assert arq.calls == [(('analyze_session', 'session-1'), {'_job_id': 'job-1:attempt:3'})]
