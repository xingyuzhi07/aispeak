import asyncio
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Protocol

class TranscriptAdapter(Protocol):
    async def transcribe(self, content: bytes, suffix: str) -> str: ...

class MockTranscriptAdapter:
    def __init__(self, transcript: str):
        self.transcript = transcript

    async def transcribe(self, content: bytes, suffix: str) -> str:
        return self.transcript

class FasterWhisperAsrAdapter:
    def __init__(self, model_name: str = "small"):
        self.model_name = model_name

    def _transcribe_sync(self, content: bytes, suffix: str) -> str:
        try:
            from faster_whisper import WhisperModel
        except ImportError:
            raise RuntimeError("未安装 faster-whisper，无法执行真实离线 ASR") from None
        with TemporaryDirectory() as directory:
            path = Path(directory) / f"input{suffix}"
            path.write_bytes(content)
            model = WhisperModel(self.model_name, device="cpu", compute_type="int8")
            segments, _ = model.transcribe(str(path), language="en", vad_filter=True)
            return " ".join(segment.text.strip() for segment in segments).strip()

    async def transcribe(self, content: bytes, suffix: str) -> str:
        return await asyncio.to_thread(self._transcribe_sync, content, suffix)
