"""Run one real MOSS-Live PCM session; credentials stay in the handshake header."""
import asyncio
import json
from pathlib import Path
from urllib.parse import urlencode
import wave
import websockets

ROOT = Path(__file__).resolve().parents[1]

def read_env() -> dict[str, str]:
    values: dict[str, str] = {}
    path = ROOT / "backend/.env"
    if path.is_file():
        for raw in path.read_text(encoding="utf-8").splitlines():
            if raw.strip() and not raw.lstrip().startswith("#") and "=" in raw:
                key, value = raw.split("=", 1)
                values[key.strip()] = value.strip().strip('"').strip("'")
    return values

async def wait_action(ws, expected: str, timeout: int = 20) -> dict:
    while True:
        message = await asyncio.wait_for(ws.recv(), timeout)
        if isinstance(message, bytes):
            continue
        event = json.loads(message)
        if event.get("action") == expected:
            return event

async def main() -> None:
    env = read_env()
    required = ["MOSS_API_KEY", "MOSS_WS_URL", "MOSS_MODEL"]
    missing = [key for key in required if not env.get(key)]
    if missing:
        raise SystemExit("缺失环境变量：" + ", ".join(missing))
    input_path = ROOT / "spikes/input_16k.wav"
    if not input_path.is_file():
        raise SystemExit("缺少 spikes/input_16k.wav，请先准备 16kHz 单声道测试录音")
    with wave.open(str(input_path), "rb") as audio:
        if (audio.getnchannels(), audio.getsampwidth(), audio.getframerate()) != (1, 2, 16000):
            raise ValueError("输入必须是 16kHz 单声道 S16LE WAV")
        pcm = audio.readframes(audio.getnframes())
    query = urlencode({"model": env["MOSS_MODEL"], "user": "m0-smoke"})
    closed = asyncio.Event()
    output_path = ROOT / "spikes/output_48k.pcm"
    async with websockets.connect(
        f"{env['MOSS_WS_URL']}?{query}",
        additional_headers={"Authorization": f"Bearer {env['MOSS_API_KEY']}"},
        ping_interval=20, ping_timeout=20, max_size=2**20,
    ) as ws:
        with output_path.open("wb") as output:
            await ws.send(json.dumps({"action": "attach_session", "session_id": None, "memory_scope": "session"}))
            attached = await wait_action(ws, "session_attached")
            print(f"session_attached: {attached.get('data', {}).get('session_id', '已收到')}")
            await ws.send(json.dumps({"action": "session.update", "session": {"reply_language": "en", "persona": {"name": "AISpeak Examiner", "prompt": "You are a concise English speaking examiner for a smoke test."}}}))
            updated = await wait_action(ws, "session.updated")
            if updated.get("data", {}).get("error"):
                raise RuntimeError("MOSS session.update 被拒绝")
            print("session.updated: 已设置")
            await ws.send(json.dumps({"action": "mic_state", "enabled": True}))

            async def receive_events() -> None:
                async for message in ws:
                    if isinstance(message, bytes):
                        output.write(message)
                        continue
                    event = json.loads(message)
                    action = event.get("action", "")
                    if "transcript" in action:
                        print(f"收到事件: {action}")
                    if action == "session.closed":
                        print(f"session.closed usage: {event.get('data', {}).get('usage', {})}")
                        closed.set()

            receiver = asyncio.create_task(receive_events())
            try:
                for offset in range(0, len(pcm), 640):
                    await ws.send(pcm[offset:offset + 640])
                    await asyncio.sleep(0.02)
                await asyncio.sleep(1)
                await ws.send(json.dumps({"action": "session.close"}))
                await asyncio.wait_for(closed.wait(), 5)
            finally:
                receiver.cancel()
                await asyncio.gather(receiver, return_exceptions=True)
    print(f"MOSS smoke 完成，音频写入: {output_path.name}")

if __name__ == "__main__":
    asyncio.run(main())
