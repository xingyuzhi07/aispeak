import pytest
from unittest.mock import AsyncMock
from uuid import uuid4
from app.api.v1 import questions

class FakeConnection:
    def __init__(self, question: dict):
        self.question = question
        self.calls = []
    async def fetch(self, sql, *args):
        self.calls.append((sql, args))
        if "from public.question_items" in sql:
            return [{"seq": 1, "prompt_text": "Prompt", "prompt_audio_path": None, "prep_seconds": 0, "speak_seconds": 45}]
        return []
    async def fetchrow(self, sql, *args):
        self.calls.append((sql, args))
        return self.question
    async def close(self):
        pass

def question_row():
    return {"id": uuid4(), "exam": "toefl", "exam_version": "toefl_2026", "task_type": "take_an_interview", "title": "Title", "topic": "education", "difficulty": 2, "instructions": {"allowed_modes": ["guided"]}, "scoring_points": ["example"], "rubric_version": "toefl_speaking_2026_v1", "content_version": 1, "source": "self-authored", "license": "self-authored"}

def current_user():
    return type("User", (), {"id": uuid4()})()

@pytest.mark.asyncio
async def test_list_filters_published_current(monkeypatch) -> None:
    fake = FakeConnection(question_row())
    monkeypatch.setattr(questions, "connection", AsyncMock(return_value=fake))
    result = await questions.list_questions(current_user(), exam="toefl")
    sql = fake.calls[0][0]
    assert "status='published'" in sql
    assert "exam_version=$1" in sql
    assert "reference_answer" not in sql
    assert result["next_cursor"] is None

@pytest.mark.asyncio
async def test_detail_does_not_leak_reference_answer(monkeypatch) -> None:
    row = question_row()
    row["reference_answer"] = "secret reference"
    fake = FakeConnection(row)
    monkeypatch.setattr(questions, "connection", AsyncMock(return_value=fake))
    result = await questions.get_question(row["id"], current_user())
    assert "reference_answer" not in result
    assert result["items"][0]["prompt_text"] == "Prompt"
