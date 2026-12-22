import asyncio
import json
import logging
from collections.abc import Awaitable, Callable
from urllib.parse import urlencode
from uuid import UUID
import websockets
from app.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()
ALLOWED_BROWSER_ACTIONS = {"playback.chunk.completed", "playback.completed", "playback.stopped", "session.close", "ping"}

async def recv_json(ws) -> dict:
    message = await ws.recv()
    if isinstance(message, bytes):
        raise RuntimeError("Expected JSON control frame, received audio")
    return json.loads(message)

async def open_moss_session(user_id: UUID, provider_session_id: str | None, examiner_prompt: str):
    query = urlencode({"model": settings.moss_model, "user": str(user_id)})
    connection = websockets.connect(
        f"{settings.moss_ws_url}?{query}",
        additional_headers={"Authorization": f"Bearer {settings.moss_api_key}"},
        ping_interval=20, ping_timeout=30, close_timeout=5, max_size=2**20, max_queue=64,
    )
    upstream = await connection
    await upstream.send(json.dumps({"action": "attach_session", "session_id": provider_session_id, "memory_scope": "session"}))
    while True:
        event = await recv_json(upstream)
        if event.get("action") == "session_attached":
            attached_id = event["data"]["session_id"]
            break
    await upstream.send(json.dumps({"action": "session.update", "session": {"reply_language": "en", "persona": {"name": "AISpeak Examiner", "prompt": examiner_prompt}}}))
    while True:
        event = await recv_json(upstream)
        if event.get("action") == "session.updated":
            if event.get("data", {}).get("error"):
                await upstream.close()
                raise RuntimeError("MOSS session configuration rejected")
            break
    voice_name = (settings.moss_voice_name or "").strip()
    if voice_name:
        # Pin the examiner voice so the frontend portrait always matches the speaker gender.
        await upstream.send(json.dumps({"action": "change_voice", "voice_name": voice_name}))
        try:
            while True:
                event = await asyncio.wait_for(recv_json(upstream), timeout=3)
                action = event.get("action")
                if action in {"voice_changed", "session.voice_changed"}:
                    break
                if action == "error":
                    logger.warning("MOSS voice change rejected: code=%s", event.get("data", {}).get("code", "unknown"))
                    break
        except (asyncio.TimeoutError, TimeoutError):
            logger.warning("MOSS voice change acknowledgement timed out")
    await upstream.send(json.dumps({"action": "mic_state", "enabled": True}))
    return upstream, attached_id

async def browser_to_moss(browser, upstream) -> None:
    while True:
        message = await browser.receive()
        if message.get("type") == "websocket.disconnect":
            break
        if message.get("bytes") is not None:
            await upstream.send(message["bytes"])
            continue
        if message.get("text") is not None:
            event = json.loads(message["text"])
            if event.get("action") not in ALLOWED_BROWSER_ACTIONS:
                await browser.send_json({"action": "error", "data": {"code": "ACTION_NOT_ALLOWED", "message": "Unsupported action"}})
                continue
            await upstream.send(json.dumps(event))

async def moss_to_browser(upstream, browser, on_event: Callable[[dict], Awaitable[None]], allow_assistant_output: bool = True) -> None:
    async for message in upstream:
        if isinstance(message, bytes):
            if allow_assistant_output:
                await browser.send_bytes(message)
        else:
            event = json.loads(message)
            action = event.get("action", "")
            if not allow_assistant_output and (action.startswith("output.transcript.") or action.startswith("response.audio.")):
                continue
            await on_event(event)
            await browser.send_text(json.dumps(event))

async def relay_realtime(browser, user_id: UUID, provider_session_id: str | None, examiner_prompt: str, on_event, allow_assistant_output: bool = True) -> None:
    upstream, attached_id = await open_moss_session(user_id, provider_session_id, examiner_prompt)
    await on_event({"action": "session_attached", "data": {"session_id": attached_id}})
    await browser.send_json({"action": "session_attached", "data": {"session_id": attached_id}})
    tasks = {
        asyncio.create_task(browser_to_moss(browser, upstream)),
        asyncio.create_task(moss_to_browser(upstream, browser, on_event, allow_assistant_output)),
    }
    try:
        done, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        for task in pending:
            task.cancel()
        await asyncio.gather(*pending, return_exceptions=True)
        for task in done:
            task.result()
    finally:
        await upstream.close()
