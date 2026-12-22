import json
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException

import app.api.v1.uploads as uploads_module
from app.api.v1.uploads import submit_text_response
from app.models.practice import TextAnswerCreate


class FakeTransaction:
    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False


class FakeRedis:
    @classmethod
    def from_url(cls, _url):
        return cls()

    async def close(self):
        return None


def patch_common(monkeypatch: pytest.MonkeyPatch, enqueued: list):
    async def fake_rate_limit(*args, **kwargs):
        return True

    async def fake_enqueue(redis, session_id, job_id, attempt_count=0):
        enqueued.append((session_id, job_id, attempt_count))
        return True

    async def fake_record_event(*args, **kwargs):
        return None

    monkeypatch.setattr(uploads_module, "enforce_rate_limit_or_degrade", fake_rate_limit)
    monkeypatch.setattr(uploads_module, "ArqRedis", FakeRedis)
    monkeypatch.setattr(uploads_module, "get_settings", lambda: SimpleNamespace(redis_url="redis://127.0.0.1:6379"))
    monkeypatch.setattr(uploads_module, "enqueue_analysis_job", fake_enqueue)
    monkeypatch.setattr(uploads_module, "record_event", fake_record_event)


@pytest.mark.asyncio
async def test_text_answer_submits_last_response_and_creates_analysis_job(monkeypatch: pytest.MonkeyPatch) -> None:
    response_id = uuid4()
    session_id = uuid4()
    user_id = uuid4()
    job_id = uuid4()
    executed = []
    closed = {"db": False}
    enqueued = []

    class FakeDB:
        async def fetchrow(self, sql, *args):
            if "for update of r,s" in sql:
                return {"id": response_id, "session_id": session_id, "status": "draft", "user_id": user_id, "session_status": "preparing"}
            if "insert into public.analysis_jobs" in sql:
                return {"id": job_id, "attempt_count": 0}
            raise AssertionError(sql)

        async def fetchval(self, sql, *args):
            if "count(*) from public.responses" in sql:
                return 0
            raise AssertionError(sql)

        async def execute(self, sql, *args):
            executed.append((sql, args))

        def transaction(self):
            return FakeTransaction()

        async def close(self):
            closed["db"] = True

    async def fake_connection():
        return FakeDB()

    patch_common(monkeypatch, enqueued)
    monkeypatch.setattr(uploads_module, "connection", fake_connection)

    response = await submit_text_response(
        response_id,
        TextAnswerCreate(text="  I like my hometown because it is quiet and convenient.  "),
        current_user=SimpleNamespace(id=user_id),
    )
    assert response.status_code == 202
    body = json.loads(response.body)
    assert body == {"session_id": str(session_id), "status": "processing", "job_id": str(job_id)}
    assert closed["db"] is True
    assert enqueued == [(str(session_id), str(job_id), 0)]
    assert any("delete from public.recordings where response_id=$1" in sql for sql, _ in executed)
    update = next(args for sql, args in executed if "transcript_source='text'" in sql)
    assert update[0] == "I like my hometown because it is quiet and convenient."
    metrics = json.loads(update[1])
    assert metrics["duration_ms"] == 0 and metrics["wpm"] is None and metrics["word_count"] == 10
    assert update[2] == response_id


@pytest.mark.asyncio
async def test_text_answer_for_non_last_item_keeps_session_recording(monkeypatch: pytest.MonkeyPatch) -> None:
    response_id = uuid4()
    session_id = uuid4()
    enqueued = []
    executed = []

    class FakeDB:
        async def fetchrow(self, sql, *args):
            if "for update of r,s" in sql:
                return {"id": response_id, "session_id": session_id, "status": "recording", "user_id": uuid4(), "session_status": "recording"}
            raise AssertionError(sql)

        async def fetchval(self, sql, *args):
            if "count(*) from public.responses" in sql:
                return 2
            raise AssertionError(sql)

        async def execute(self, sql, *args):
            executed.append((sql, args))

        def transaction(self):
            return FakeTransaction()

        async def close(self):
            return None

    async def fake_connection():
        return FakeDB()

    patch_common(monkeypatch, enqueued)
    monkeypatch.setattr(uploads_module, "connection", fake_connection)

    response = await submit_text_response(response_id, TextAnswerCreate(text="A short typed answer."), current_user=SimpleNamespace(id=uuid4()))
    body = json.loads(response.body)
    assert body["status"] == "recording" and body["job_id"] is None
    assert enqueued == []
    assert not any("insert into public.analysis_jobs" in sql for sql, _ in executed)


@pytest.mark.asyncio
async def test_text_answer_rejects_other_user_and_short_text(monkeypatch: pytest.MonkeyPatch) -> None:
    enqueued = []
    patch_common(monkeypatch, enqueued)

    class EmptyDB:
        async def fetchrow(self, *args, **kwargs):
            return None

        def transaction(self):
            return FakeTransaction()

        async def close(self):
            return None

    async def fake_connection():
        return EmptyDB()

    monkeypatch.setattr(uploads_module, "connection", fake_connection)
    with pytest.raises(HTTPException) as not_found:
        await submit_text_response(uuid4(), TextAnswerCreate(text="hello"), current_user=SimpleNamespace(id=uuid4()))
    assert not_found.value.status_code == 404

    with pytest.raises(HTTPException) as too_short:
        await submit_text_response(uuid4(), TextAnswerCreate(text=" a "), current_user=SimpleNamespace(id=uuid4()))
    assert too_short.value.status_code == 422


@pytest.mark.asyncio
async def test_text_answer_is_idempotent_when_already_submitted(monkeypatch: pytest.MonkeyPatch) -> None:
    response_id = uuid4()
    session_id = uuid4()
    job_id = uuid4()
    enqueued = []

    class FakeDB:
        async def fetchrow(self, sql, *args):
            if "for update of r,s" in sql:
                return {"id": response_id, "session_id": session_id, "status": "submitted", "user_id": uuid4(), "session_status": "processing"}
            raise AssertionError(sql)

        async def fetchval(self, sql, *args):
            if "select id from public.analysis_jobs" in sql:
                return job_id
            raise AssertionError(sql)

        async def execute(self, *args, **kwargs):
            raise AssertionError("submitted response must not be mutated again")

        def transaction(self):
            return FakeTransaction()

        async def close(self):
            return None

    async def fake_connection():
        return FakeDB()

    patch_common(monkeypatch, enqueued)
    monkeypatch.setattr(uploads_module, "connection", fake_connection)
    response = await submit_text_response(response_id, TextAnswerCreate(text="duplicate"), current_user=SimpleNamespace(id=uuid4()))
    assert response.status_code == 202
    assert json.loads(response.body)["job_id"] == str(job_id)
    assert enqueued == []
