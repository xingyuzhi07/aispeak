import asyncio
import time

import pytest
from app.api.v1.sessions import build_rules_snapshot
from app.core.jobs import enqueue_analysis_job
from app.services.storage import extension_for, normalize_mime
from app.workers.analysis import reconcile_queued_jobs, cleanup_expired_recordings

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

@pytest.mark.asyncio
async def test_expired_recordings_are_deleted_only_after_storage_removal(monkeypatch: pytest.MonkeyPatch) -> None:
    class Transaction:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return None

    class FakeDb:
        def __init__(self):
            self.calls = []

        async def fetch(self, _query, *_args):
            return [{"id": "recording-1", "storage_path": "user/session/recording.wav"}]

        def transaction(self):
            return Transaction()

        async def execute(self, query, *args):
            self.calls.append((query, args))

        async def close(self):
            return None

    class Bucket:
        def __init__(self):
            self.removed = []

        def remove(self, paths):
            self.removed.append(paths)

    class Storage:
        def __init__(self, bucket):
            self.bucket = bucket

        def from_(self, _name):
            return self.bucket

    db = FakeDb()
    bucket = Bucket()

    async def fake_connect(_url):
        return db

    monkeypatch.setattr("app.workers.analysis.asyncpg.connect", fake_connect)
    await cleanup_expired_recordings({"storage": Storage(bucket)})
    assert bucket.removed == [["user/session/recording.wav"]]
    assert len(db.calls) == 2

@pytest.mark.asyncio
async def test_enqueue_analysis_job_defers_without_raising_when_redis_fails() -> None:
    class FailingArq:
        async def enqueue_job(self, *args, **kwargs):
            raise ConnectionError("redis unavailable")

    assert await enqueue_analysis_job(FailingArq(), "session-1", "job-1", 0) is False

@pytest.mark.asyncio
async def test_enqueue_analysis_job_times_out_quickly() -> None:
    class SlowArq:
        async def enqueue_job(self, *args, **kwargs):
            await asyncio.sleep(0.5)

    started = time.monotonic()
    assert await enqueue_analysis_job(SlowArq(), "session-1", "job-1", 0, timeout_seconds=0.02) is False
    assert time.monotonic() - started < 0.3

@pytest.mark.asyncio
async def test_enqueue_analysis_job_uses_attempt_scoped_job_id() -> None:
    class FakeArq:
        def __init__(self):
            self.calls = []

        async def enqueue_job(self, *args, **kwargs):
            self.calls.append((args, kwargs))
            return object()

    arq = FakeArq()
    assert await enqueue_analysis_job(arq, "session-1", "job-1", 2) is True
    assert arq.calls == [(("analyze_session", "session-1"), {"_job_id": "job-1:attempt:3"})]


@pytest.mark.asyncio
async def test_verification_cleanup_expires_codes_and_unverified_accounts(monkeypatch: pytest.MonkeyPatch) -> None:
    from types import SimpleNamespace
    from app.workers.analysis import cleanup_verification_data

    class FakeDb:
        def __init__(self):
            self.executed = []
            self.fetched = []

        async def execute(self, query, *args):
            self.executed.append(query)

        async def fetch(self, query, *args):
            self.fetched.append((query, args))
            return [{"id": "old-user-1"}]

        async def close(self):
            return None

    db = FakeDb()
    deleted = []

    class AdminApi:
        def delete_user(self, user_id):
            deleted.append(user_id)

    admin = SimpleNamespace(auth=SimpleNamespace(admin=AdminApi()))

    async def fake_connect(_url):
        return db

    monkeypatch.setattr("app.workers.analysis.asyncpg.connect", fake_connect)
    monkeypatch.setattr("app.workers.analysis.asyncio.to_thread", lambda fn, *args: asyncio.sleep(0, result=fn(*args)))
    await cleanup_verification_data({"admin": admin})
    assert any("delete from public.email_verification_codes" in query for query in db.executed)
    assert len(db.fetched) == 1 and db.fetched[0][1] == (7,)
    assert deleted == ["old-user-1"]
