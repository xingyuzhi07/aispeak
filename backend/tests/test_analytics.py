import pytest
from uuid import uuid4
from app.services.analytics import anonymous_key, record_event

class FakeDb:
    def __init__(self):
        self.calls = []
    async def execute(self, sql, *args):
        self.calls.append((sql, args))

@pytest.mark.asyncio
async def test_analytics_allows_only_non_sensitive_whitelist_fields() -> None:
    db = FakeDb()
    user_id = uuid4()
    await record_event(db, user_id=user_id, event_name="practice_started", anonymous_user_key=anonymous_key(user_id), properties={"exam": "ielts", "transcript": "private", "email": "private@example.com", "mode": "guided"})
    _, args = db.calls[0]
    assert args[2] == "practice_started"
    assert "ielts" in args[3]
    assert "private" not in args[3]
    assert "private@example.com" not in args[3]
    assert "guided" in args[3]

def test_anonymous_key_is_stable_and_not_raw_uuid() -> None:
    user_id = uuid4()
    assert anonymous_key(user_id) == anonymous_key(user_id)
    assert str(user_id) not in anonymous_key(user_id)

@pytest.mark.asyncio
async def test_analytics_drops_nested_and_sensitive_fields() -> None:
    db = FakeDb()
    properties = {
        "exam": "ielts", "task_type": "ielts_part_2", "mode": "strict", "content_version": 1,
        "prompt_version": "p1", "rubric_version": "r1", "model_version": "m1", "latency_ms": 12,
        "failure_code": None, "audio": [1, 2], "transcript": "private", "email": "private@example.com",
        "authorization": "secret", "nested": {"text": "private"}, "free_text": "private",
    }
    await record_event(db, user_id=uuid4(), event_name="practice_started", anonymous_user_key="key", properties=properties)
    _, args = db.calls[0]
    assert args[3] == '{"exam": "ielts", "task_type": "ielts_part_2", "mode": "strict", "content_version": 1, "prompt_version": "p1", "rubric_version": "r1", "model_version": "m1", "latency_ms": 12, "failure_code": null}'
