import asyncio
import json
from uuid import uuid4
import pytest
from app.integrations.moss_live import ALLOWED_BROWSER_ACTIONS, browser_to_moss, moss_to_browser
import app.api.v1.realtime as realtime_module
from app.api.v1.realtime import RealtimeEventStore, examiner_prompt, is_strict_monologue

class FakeBrowser:
    def __init__(self, messages):
        self.messages = iter(messages)
        self.events = []

    async def receive(self):
        return next(self.messages)

    async def send_json(self, event):
        self.events.append(event)

class FakeUpstream:
    def __init__(self):
        self.messages = []

    async def send(self, message):
        self.messages.append(message)

@pytest.mark.asyncio
async def test_browser_relay_allows_only_pcm_and_receipt_actions() -> None:
    browser = FakeBrowser([
        {"bytes": b"pcm"},
        {"text": json.dumps({"action": "session.update", "prompt": "untrusted"})},
        {"text": json.dumps({"action": "playback.stopped", "run_id": "run", "turn_id": "turn"})},
        {"type": "websocket.disconnect"},
    ])
    upstream = FakeUpstream()
    await browser_to_moss(browser, upstream)
    assert upstream.messages[0] == b"pcm"
    assert json.loads(upstream.messages[1])["action"] == "playback.stopped"
    assert len(upstream.messages) == 2
    assert browser.events[0]["data"]["code"] == "ACTION_NOT_ALLOWED"
    assert ALLOWED_BROWSER_ACTIONS == {"playback.chunk.completed", "playback.completed", "playback.stopped", "session.close", "ping"}

class OutputBrowser:
    def __init__(self):
        self.binary = []
        self.text = []

    async def send_bytes(self, message):
        self.binary.append(message)

    async def send_text(self, message):
        self.text.append(message)

class OutputUpstream:
    def __init__(self, messages):
        self.messages = messages

    def __aiter__(self):
        async def iterate():
            for message in self.messages:
                yield message
        return iterate()

@pytest.mark.asyncio
async def test_strict_monologue_drops_assistant_audio_and_transcript() -> None:
    rules = {"mode": "strict", "task_type": "ielts_part_2"}
    assert is_strict_monologue(rules) is True
    assert "Do not ask follow-up questions" in examiner_prompt(rules)
    upstream = OutputUpstream([b"audio", json.dumps({"action": "output.transcript.done", "data": {}}), json.dumps({"action": "response.audio.stop", "data": {}}), json.dumps({"action": "input.transcript.done", "data": {}})])
    browser = OutputBrowser()
    events = []

    async def on_event(event):
        events.append(event)

    await moss_to_browser(upstream, browser, on_event, allow_assistant_output=False)
    assert browser.binary == []
    assert len(browser.text) == 1
    assert [event["action"] for event in events] == ["input.transcript.done"]

def test_guided_interview_allows_follow_up() -> None:
    rules = {"mode": "guided", "task_type": "take_an_interview"}
    assert is_strict_monologue(rules) is False
    assert "follow-up" in examiner_prompt(rules)

@pytest.mark.asyncio
async def test_session_closed_records_usage_without_regressing_submitted_status(monkeypatch) -> None:
    executed = []

    class FakeDB:
        async def execute(self, sql, *args):
            executed.append((sql, args))

        async def close(self):
            return None

    async def fake_connection():
        return FakeDB()

    monkeypatch.setattr(realtime_module, "connection", fake_connection)
    store = RealtimeEventStore(uuid4(), uuid4())
    try:
        await store.persist({"action": "session.closed", "data": {"usage": {"audio_duration_ms": 1234}}})
    finally:
        store.task.cancel()
        await asyncio.gather(store.task, return_exceptions=True)
        await store.close()
    assert len(executed) == 2
    usage_sql, usage_args = executed[0]
    assert "insert into public.usage_events" in usage_sql
    assert usage_args[2] == 1234
    assert json.loads(usage_args[3])["audio_duration_ms"] == 1234
    assert "'milliseconds'" in usage_sql
    status_sql, _ = executed[1]
    assert "status in ('ready','preparing','recording')" in status_sql
    assert "submitted" not in status_sql and "processing" not in status_sql

@pytest.mark.asyncio
async def test_event_store_skips_intermediate_events_and_reuses_connection(monkeypatch) -> None:
    connections = 0
    executed = []

    class TrackingDB:
        async def execute(self, sql, *args):
            executed.append(sql)

        async def close(self):
            return None

    async def fake_connection():
        nonlocal connections
        connections += 1
        return TrackingDB()

    monkeypatch.setattr(realtime_module, "connection", fake_connection)
    store = RealtimeEventStore(uuid4(), uuid4())
    try:
        await store.persist({"action": "input.transcript.updated", "data": {"text": "partial", "turn": 1}})
        await store.persist({"action": "response.audio.context", "data": {"run_id": "r", "turn_id": "t", "chunk_id": "c"}})
        await store.persist({"action": "input.transcript.done", "data": {"text": "final", "turn": 1, "turn_id": "t1"}})
        await store.persist({"action": "session.closed", "data": {"usage": {"audio_duration_ms": 500}}})
    finally:
        store.task.cancel()
        await asyncio.gather(store.task, return_exceptions=True)
        await store.close()
    assert connections == 1
    assert len(executed) == 3
    assert "insert into public.turns" in executed[0]
    assert "insert into public.usage_events" in executed[1]
    assert "update public.practice_sessions" in executed[2]
