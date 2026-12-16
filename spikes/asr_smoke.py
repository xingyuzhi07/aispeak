"""Run one local FasterWhisper transcription without cloud ASR."""
import asyncio
from pathlib import Path
from app.core.config import get_settings
from app.services.transcription import FasterWhisperAsrAdapter

ROOT = Path(__file__).resolve().parents[1]

async def main() -> None:
    transcript = await FasterWhisperAsrAdapter(get_settings().whisper_model_path).transcribe((ROOT / "spikes/input_16k.wav").read_bytes(), ".wav")
    print("FasterWhisper 真实转写: 已设置")
    print(f"转写文本: {transcript}")
    if not transcript.strip():
        raise RuntimeError("转写为空")

if __name__ == "__main__":
    asyncio.run(main())
