from pathlib import Path
import pytest
from app.services.audio import inspect_audio

ROOT = Path(__file__).resolve().parents[2]

@pytest.mark.asyncio
async def test_real_wav_passes_ffprobe_quality_check() -> None:
    content = (ROOT / "spikes/input_16k.wav").read_bytes()
    quality = await inspect_audio(content, ".wav")
    assert quality.scorable is True
    assert quality.duration_ms > 1000
    assert quality.mean_volume_db is not None

@pytest.mark.asyncio
async def test_invalid_audio_is_unscorable() -> None:
    quality = await inspect_audio(b"not audio", ".wav")
    assert quality.scorable is False
    assert quality.reason == "无法解码音频"
