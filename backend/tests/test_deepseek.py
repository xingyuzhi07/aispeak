import json
from types import SimpleNamespace
from unittest.mock import AsyncMock
import pytest
from app.integrations.deepseek import DeepSeekAnalyzer

@pytest.mark.asyncio
async def test_deepseek_uses_json_and_disabled_thinking() -> None:
    analyzer = DeepSeekAnalyzer("test-key", "https://api.deepseek.com")
    candidate = {
        "raw_score_estimate": None,
        "dimensions": [{"id": "fluency", "score": 6}],
        "strengths": [{"text": "Clear", "evidence": "one two"}],
        "improvements": [{"dimension": "fluency", "priority": 1, "evidence": "one two", "issue": "Issue", "suggestion": "Suggestion", "rewrite": "Rewrite", "next_drill": "Drill", "citation_ids": []}],
        "confidence": "low", "unassessed_dimensions": ["phoneme_accuracy"],
    }
    response = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps(candidate)))],
        model="deepseek-flash-test",
        usage=SimpleNamespace(prompt_tokens=10, completion_tokens=20),
    )
    create = AsyncMock(return_value=response)
    analyzer.client.chat.completions.create = create
    result, usage = await analyzer.analyze(rubric={}, transcript="one two", contexts=[], metrics={}, exam="ielts", task_type="ielts_part_1")
    assert result.improvements[0].evidence == "one two"
    assert usage == {"model": "deepseek-flash-test", "input_tokens": 10, "output_tokens": 20}
    kwargs = create.await_args.kwargs
    assert kwargs["response_format"] == {"type": "json_object"}
    assert kwargs["extra_body"] == {"thinking": {"type": "disabled"}}
    assert kwargs["temperature"] == 0
    assert kwargs["max_tokens"] == 4000
    user_payload = json.loads(kwargs["messages"][1]["content"])
    entries = user_payload["required_shape"]["dimensions"]
    assert [entry["id"] for entry in entries] == ["fluency_coherence", "lexical_resource", "grammatical_range_accuracy", "pronunciation"]
    assert entries[-1]["score"] is None
    assert "required dimension entries" in kwargs["messages"][0]["content"]
