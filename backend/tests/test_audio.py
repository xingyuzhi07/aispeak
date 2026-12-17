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

@pytest.mark.asyncio
async def test_webm_without_metadata_duration_uses_decode_timestamp(monkeypatch: pytest.MonkeyPatch) -> None:
    responses = iter([
        (b'{"format":{}}', b"", 0),
        (b"", b"frame= 100 time=00:00:02.50\n[Parsed_volumedetect_0] mean_volume: -20.0 dB", 0),
    ])

    async def fake_run_process(*args: str) -> tuple[bytes, bytes, int]:
        return next(responses)

    monkeypatch.setattr("app.services.audio.run_process", fake_run_process)
    quality = await inspect_audio(b"webm", ".webm")
    assert quality.scorable is True
    assert quality.duration_ms == 2500
    assert quality.mean_volume_db == -20.0
