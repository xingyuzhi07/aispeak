import json
import pytest
from app.integrations.moss_live import ALLOWED_BROWSER_ACTIONS, browser_to_moss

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
