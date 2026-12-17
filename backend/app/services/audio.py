import asyncio
import json
import re
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

@dataclass(frozen=True)
class AudioQuality:
    scorable: bool
    reason: str
    duration_ms: int
    mean_volume_db: float | None

async def run_process(*args: str) -> tuple[bytes, bytes, int]:
    process = await asyncio.create_subprocess_exec(*args, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
    stdout, stderr = await process.communicate()
    return stdout, stderr, process.returncode

async def inspect_audio(content: bytes, suffix: str) -> AudioQuality:
    with TemporaryDirectory() as directory:
        path = Path(directory) / f"input{suffix}"
        path.write_bytes(content)
        stdout, stderr, code = await run_process(
            "ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", str(path),
        )
        if code != 0:
            return AudioQuality(False, "无法解码音频", 0, None)
        duration = None
        try:
            raw_duration = json.loads(stdout)["format"]["duration"]
            duration = float(raw_duration)
        except (KeyError, TypeError, ValueError):
            pass
        _, volume_stderr, volume_code = await run_process(
            "ffmpeg", "-hide_banner", "-i", str(path), "-af", "volumedetect", "-f", "null", "-",
        )
        if volume_code != 0:
            return AudioQuality(False, "无法解码音频", 0, None)
        mean_volume = None
        for line in volume_stderr.decode(errors="ignore").splitlines():
            if "mean_volume:" in line:
                mean_volume = float(line.split("mean_volume:", 1)[1].replace("dB", "").strip())
        if duration is None:
            timestamps = re.findall(rb"time=(\d+):(\d+):(\d+(?:\.\d+)?)", volume_stderr)
            if timestamps:
                hours, minutes, seconds = timestamps[-1]
                duration = int(hours) * 3600 + int(minutes) * 60 + float(seconds)
        if duration is None:
            return AudioQuality(False, "无法确定音频时长", 0, mean_volume)
        duration_ms = round(duration * 1000)
        if duration_ms < 1000:
            return AudioQuality(False, "有效语音过短", duration_ms, None)
        if mean_volume is not None and mean_volume < -50:
            return AudioQuality(False, "音量过低，无法可靠分析", duration_ms, mean_volume)
        return AudioQuality(True, "", duration_ms, mean_volume)
