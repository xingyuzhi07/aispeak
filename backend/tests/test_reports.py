from datetime import datetime
from decimal import Decimal
from types import SimpleNamespace
from uuid import uuid4
import pytest
import app.api.v1.reports as reports_module
from app.api.v1.reports import FeedbackCreate, report_payload, retry_analysis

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

class FakeTransaction:
    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False

class FakeRetryDB:
    def __init__(self):
        self.statements = []

    async def fetchrow(self, sql, *args):
        self.statements.append(("fetchrow", sql, args))
        if sql.lstrip().startswith("select id,status from public.practice_sessions"):
            return {"id": "s1", "status": "failed"}
        if "update public.analysis_jobs" in sql:
            return {"id": "job-1", "attempt_count": 4}
        return None

    async def execute(self, sql, *args):
        self.statements.append(("execute", sql, args))

    def transaction(self):
        return FakeTransaction()

    async def close(self):
        return None

class FakeRedis:
    def __init__(self):
        self.enqueued = []

    async def enqueue_job(self, name, *args, **kwargs):
        self.enqueued.append((name, args, kwargs))

    async def close(self):
        return None

@pytest.mark.asyncio
async def test_retry_analysis_requeues_transcribed_responses_and_extends_attempt_budget(monkeypatch) -> None:
    db = FakeRetryDB()
    redis = FakeRedis()

    async def fake_connection():
        return db

    class FakeArqRedis:
        @classmethod
        def from_url(cls, _url):
            return redis

    monkeypatch.setattr(reports_module, "connection", fake_connection)
    monkeypatch.setattr(reports_module, "ArqRedis", FakeArqRedis)
    monkeypatch.setattr(reports_module, "get_settings", lambda: SimpleNamespace(redis_url="redis://localhost:6379/0"))
    session_id = uuid4()
    result = await retry_analysis(session_id, current_user=SimpleNamespace(id=uuid4()))
    assert result == {"session_id": str(session_id), "status": "processing", "job_id": "job-1"}
    job_sql = next(sql for kind, sql, _ in db.statements if kind == "fetchrow" and "update public.analysis_jobs" in sql)
    assert "max_attempts=GREATEST(max_attempts,attempt_count+1)" in job_sql
    response_sql = next(sql for kind, sql, _ in db.statements if kind == "execute" and "public.responses" in sql)
    assert "status='submitted'" in response_sql and "status='transcribed'" in response_sql
    assert redis.enqueued == [("analyze_session", (str(session_id),), {"_job_id": "job-1:attempt:5"})]

@pytest.mark.asyncio
async def test_retry_analysis_returns_processing_when_enqueue_is_deferred(monkeypatch) -> None:
    db = FakeRetryDB()

    class FailingRedis(FakeRedis):
        async def enqueue_job(self, *args, **kwargs):
            raise ConnectionError("redis unavailable")

    redis = FailingRedis()

    async def fake_connection():
        return db

    class FakeArqRedis:
        @classmethod
        def from_url(cls, _url):
            return redis

    monkeypatch.setattr(reports_module, "connection", fake_connection)
    monkeypatch.setattr(reports_module, "ArqRedis", FakeArqRedis)
    monkeypatch.setattr(reports_module, "get_settings", lambda: SimpleNamespace(redis_url="redis://localhost:6379/0"))
    session_id = uuid4()
    result = await retry_analysis(session_id, current_user=SimpleNamespace(id=uuid4()))
    assert result == {"session_id": str(session_id), "status": "processing", "job_id": "job-1"}
    assert db.statements and db.statements[0][0] == "fetchrow"
    assert any("set status='queued'" in sql for kind, sql, _ in db.statements if kind == "fetchrow")
