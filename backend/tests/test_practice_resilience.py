import json
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException

import app.api.v1.realtime as realtime_module
import app.api.v1.sessions as sessions_module
import app.api.v1.uploads as uploads_module
import app.core.rate_limit as rate_limit_module
from app.api.v1.realtime import create_realtime_ticket
from app.api.v1.sessions import create_session
from app.api.v1.uploads import create_upload_grant, submit_response
from app.models.practice import SessionCreate, UploadGrantCreate


class FakeTransaction:
    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False


class FailingRedis:
    def __init__(self, count: int = 1):
        self.count = count

    async def incr(self, key):
        if self.count is None:
            raise ConnectionError("redis unavailable")
        return self.count

    async def expire(self, key, seconds):
        return True

    async def enqueue_job(self, *args, **kwargs):
        raise ConnectionError("redis unavailable")

    async def close(self):
        return None


class FakeArqRedis:
    redis = None

    @classmethod
    def from_url(cls, _url):
        return cls.redis


@pytest.mark.asyncio
async def test_create_session_proceeds_without_redis_in_development(monkeypatch: pytest.MonkeyPatch) -> None:
    session_id = uuid4()
    user_id = uuid4()
    closed = {"db": False}

    class FakeDB:
        async def fetchval(self, sql, *args):
            if "select id from public.practice_sessions where user_id" in sql:
                return None
            if "count(distinct session_id)" in sql:
                return 0
            if "insert into public.practice_sessions" in sql:
                return session_id
            raise AssertionError(f"unexpected fetchval: {sql}")

        async def fetchrow(self, sql, *args):
            if "from public.questions where id=$1" in sql:
                return {
                    "exam": "ielts",
                    "task_type": "ielts_part_2",
                    "rubric_version": "ielts_speaking_v1",
                    "instructions": json.dumps({"allowed_modes": ["strict"]}),
                }
            raise AssertionError(f"unexpected fetchrow: {sql}")

        async def fetch(self, sql, *args):
            if "from public.question_items" in sql:
                return [{"id": uuid4(), "seq": 1, "prompt_text": "Describe a skill", "prompt_audio_path": None, "prep_seconds": 60, "speak_seconds": 120}]
            raise AssertionError(f"unexpected fetch: {sql}")

        def transaction(self):
            return FakeTransaction()

        async def execute(self, sql, *args):
            return None

        async def close(self):
            closed["db"] = True

    async def fake_connection():
        return FakeDB()

    async def fake_record_event(*args, **kwargs):
        return None

    async def fake_session_payload(db, sid, uid):
        return {"id": str(sid), "status": "ready"}

    FakeArqRedis.redis = FailingRedis(count=None)
    monkeypatch.setattr(sessions_module, "connection", fake_connection)
    monkeypatch.setattr(sessions_module, "record_event", fake_record_event)
    monkeypatch.setattr(sessions_module, "session_payload", fake_session_payload)
    monkeypatch.setattr(sessions_module, "ArqRedis", FakeArqRedis)
    monkeypatch.setattr(sessions_module, "get_settings", lambda: SimpleNamespace(redis_url="redis://127.0.0.1:6399"))
    monkeypatch.setattr(rate_limit_module, "get_settings", lambda: SimpleNamespace(environment="development"))

    response = await create_session(
        SessionCreate(question_id=uuid4(), mode="strict"),
        current_user=SimpleNamespace(id=user_id),
        idempotency_key="idempotency-key-1234",
    )
    assert response.status_code == 201
    assert json.loads(response.body) == {"id": str(session_id), "status": "ready"}
    assert closed["db"] is True


@pytest.mark.asyncio
async def test_create_session_fails_closed_with_503_in_production(monkeypatch: pytest.MonkeyPatch) -> None:
    async def failing_connection():
        raise AssertionError("database must not be touched when the production rate limit is unavailable")

    FakeArqRedis.redis = FailingRedis(count=None)
    monkeypatch.setattr(sessions_module, "connection", failing_connection)
    monkeypatch.setattr(sessions_module, "ArqRedis", FakeArqRedis)
    monkeypatch.setattr(sessions_module, "get_settings", lambda: SimpleNamespace(redis_url="redis://127.0.0.1:6399"))
    monkeypatch.setattr(rate_limit_module, "get_settings", lambda: SimpleNamespace(environment="production"))

    with pytest.raises(HTTPException) as error:
        await create_session(
            SessionCreate(question_id=uuid4(), mode="strict"),
            current_user=SimpleNamespace(id=uuid4()),
            idempotency_key="idempotency-key-1234",
        )
    assert error.value.status_code == 503
    assert getattr(error.value, "code", None) == "RATE_LIMIT_UNAVAILABLE"


@pytest.mark.asyncio
async def test_create_session_keeps_rate_limit_429_without_opening_database(monkeypatch: pytest.MonkeyPatch) -> None:
    async def failing_connection():
        raise AssertionError("database must not be touched when the rate limit rejects the request")

    FakeArqRedis.redis = FailingRedis(count=999)
    monkeypatch.setattr(sessions_module, "connection", failing_connection)
    monkeypatch.setattr(sessions_module, "ArqRedis", FakeArqRedis)
    monkeypatch.setattr(sessions_module, "get_settings", lambda: SimpleNamespace(redis_url="redis://127.0.0.1:6379"))
    monkeypatch.setattr(rate_limit_module, "get_settings", lambda: SimpleNamespace(environment="development"))

    with pytest.raises(HTTPException) as error:
        await create_session(
            SessionCreate(question_id=uuid4(), mode="strict"),
            current_user=SimpleNamespace(id=uuid4()),
            idempotency_key="idempotency-key-1234",
        )
    assert error.value.status_code == 429


@pytest.mark.asyncio
async def test_upload_grant_proceeds_without_redis_in_development(monkeypatch: pytest.MonkeyPatch) -> None:
    response_id = uuid4()
    session_id = uuid4()
    user_id = uuid4()
    closed = {"db": False}

    class FakeBucket:
        def create_signed_upload_url(self, path):
            assert path == f"{user_id}/{session_id}/{response_id}.webm"
            return {"token": "signed-upload-token"}

    class FakeStorage:
        def from_(self, name):
            assert name == "recordings"
            return FakeBucket()

    class FakeDB:
        async def fetchrow(self, sql, *args):
            assert "from public.responses r join public.practice_sessions s" in sql
            return {"id": response_id, "session_id": session_id, "response_status": "draft", "session_status": "ready"}

        def transaction(self):
            return FakeTransaction()

        async def execute(self, sql, *args):
            return None

        async def close(self):
            closed["db"] = True

    async def fake_connection():
        return FakeDB()

    FakeArqRedis.redis = FailingRedis(count=None)
    monkeypatch.setattr(uploads_module, "connection", fake_connection)
    monkeypatch.setattr(uploads_module, "ArqRedis", FakeArqRedis)
    monkeypatch.setattr(uploads_module, "get_settings", lambda: SimpleNamespace(redis_url="redis://127.0.0.1:6399"))
    monkeypatch.setattr(uploads_module, "get_admin_supabase", lambda: SimpleNamespace(storage=FakeStorage()))
    monkeypatch.setattr(rate_limit_module, "get_settings", lambda: SimpleNamespace(environment="development"))

    result = await create_upload_grant(
        response_id,
        UploadGrantCreate(mime_type="audio/webm;codecs=opus"),
        current_user=SimpleNamespace(id=user_id),
    )
    assert result["token"] == "signed-upload-token"
    assert result["path"].startswith(f"{user_id}/{session_id}/")
    assert closed["db"] is True


@pytest.mark.asyncio
async def test_submit_response_returns_202_when_enqueue_is_deferred(monkeypatch: pytest.MonkeyPatch) -> None:
    response_id = uuid4()
    session_id = uuid4()
    recording_id = uuid4()
    job_id = uuid4()
    user_id = uuid4()
    closed = {"db": False}
    executed: list[str] = []

    class FakeBucket:
        def download(self, path):
            assert path == f"{user_id}/{session_id}/{response_id}.webm"
            return b"fake-webm-audio"

    class FakeStorage:
        def from_(self, name):
            assert name == "recordings"
            return FakeBucket()

    class FakeDB:
        async def fetchrow(self, sql, *args):
            if "from public.responses r" in sql and "s.user_id=$2" in sql and "for update of r,s" in sql:
                return {"id": response_id, "session_id": session_id, "status": "recording", "user_id": user_id, "session_status": "recording"}
            if "select * from public.recordings where response_id=$1" in sql:
                return {"id": recording_id, "storage_path": f"{user_id}/{session_id}/{response_id}.webm", "upload_status": "pending_upload"}
            if "insert into public.analysis_jobs" in sql:
                return {"id": job_id, "attempt_count": 0}
            raise AssertionError(f"unexpected fetchrow: {sql}")

        async def fetchval(self, sql, *args):
            assert "count(*) from public.responses" in sql
            return 0

        def transaction(self):
            return FakeTransaction()

        async def execute(self, sql, *args):
            executed.append(sql)
            return None

        async def close(self):
            closed["db"] = True

    async def fake_connection():
        return FakeDB()

    async def fake_record_event(*args, **kwargs):
        return None

    FakeArqRedis.redis = FailingRedis(count=1)
    monkeypatch.setattr(uploads_module, "connection", fake_connection)
    monkeypatch.setattr(uploads_module, "record_event", fake_record_event)
    monkeypatch.setattr(uploads_module, "ArqRedis", FakeArqRedis)
    monkeypatch.setattr(uploads_module, "get_settings", lambda: SimpleNamespace(redis_url="redis://127.0.0.1:6399"))
    monkeypatch.setattr(uploads_module, "get_admin_supabase", lambda: SimpleNamespace(storage=FakeStorage()))

    response = await submit_response(response_id, current_user=SimpleNamespace(id=user_id), idempotency_key="idempotency-key-1234")
    assert response.status_code == 202
    assert json.loads(response.body)["job_id"] == str(job_id)
    assert any("update public.responses set status='submitted'" in sql for sql in executed)
    assert closed["db"] is True


@pytest.mark.asyncio
async def test_realtime_ticket_returns_503_problem_when_redis_is_unavailable(monkeypatch: pytest.MonkeyPatch) -> None:
    session_id = uuid4()
    user_id = uuid4()
    closed = {"db": False}

    class FakeDB:
        async def fetchrow(self, sql, *args):
            return {"id": session_id, "status": "ready"}

        async def close(self):
            closed["db"] = True

    async def fake_connection():
        return FakeDB()

    async def fake_quota(*args, **kwargs):
        return None

    FakeArqRedis.redis = FailingRedis(count=None)
    monkeypatch.setattr(realtime_module, "connection", fake_connection)
    monkeypatch.setattr(realtime_module, "assert_realtime_quota", fake_quota)
    monkeypatch.setattr(realtime_module, "ArqRedis", FakeArqRedis)

    with pytest.raises(HTTPException) as error:
        await create_realtime_ticket(session_id, current_user=SimpleNamespace(id=user_id))
    assert error.value.status_code == 503
    assert getattr(error.value, "code", None) == "REALTIME_UNAVAILABLE"
    assert "录音会继续" in error.value.detail
    assert closed["db"] is True


@pytest.mark.asyncio
async def test_realtime_ticket_keeps_rate_limit_429(monkeypatch: pytest.MonkeyPatch) -> None:
    session_id = uuid4()

    class FakeDB:
        async def fetchrow(self, sql, *args):
            return {"id": session_id, "status": "ready"}

        async def close(self):
            return None

    async def fake_connection():
        return FakeDB()

    async def fake_quota(*args, **kwargs):
        return None

    FakeArqRedis.redis = FailingRedis(count=999)
    monkeypatch.setattr(realtime_module, "connection", fake_connection)
    monkeypatch.setattr(realtime_module, "assert_realtime_quota", fake_quota)
    monkeypatch.setattr(realtime_module, "ArqRedis", FakeArqRedis)

    with pytest.raises(HTTPException) as error:
        await create_realtime_ticket(session_id, current_user=SimpleNamespace(id=uuid4()))
    assert error.value.status_code == 429