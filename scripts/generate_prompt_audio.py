"""Generate and upload only the four existing draft prompt sets using local Windows TTS."""
import json
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from supabase import create_client
from validate_questions import ROOT, validate_document

PROVENANCE = {
    "generator": "Windows System.Speech.Synthesis.SpeechSynthesizer",
    "source": "self-authored prompt text",
    "reviewed_by": "Qoder AI 辅助审题（非真人）",
    "human_review": "pending",
}

def read_env() -> dict[str, str]:
    values = {}
    for raw in (ROOT / "backend/.env").read_text(encoding="utf-8").splitlines():
        if raw.strip() and not raw.lstrip().startswith("#") and "=" in raw:
            key, value = raw.split("=", 1)
            values[key.strip()] = value.strip().strip('"').strip("'")
    return values

def synthesize(text: str, destination: Path) -> None:
    raw_path = destination.with_suffix(".raw.wav")
    escaped_text = text.replace("'", "''")
    escaped_path = str(raw_path).replace("'", "''")
    command = (
        "Add-Type -AssemblyName System.Speech; "
        "$speaker=New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        "$speaker.Rate=0; "
        f"$speaker.SetOutputToWaveFile('{escaped_path}'); "
        f"$speaker.Speak('{escaped_text}'); "
        "$speaker.Dispose()"
    )
    subprocess.run(["powershell.exe", "-NoProfile", "-Command", command], check=True, capture_output=True, timeout=60)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(raw_path), "-ar", "16000", "-ac", "1", "-c:a", "pcm_s16le", str(destination)], check=True, capture_output=True, timeout=60)
    probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(destination)], check=True, capture_output=True, text=True, timeout=30)
    if float(probe.stdout.strip()) <= 0:
        raise RuntimeError("TTS 音频时长无效")

def main() -> None:
    seed_path = ROOT / "data/questions_seed.json"
    document = json.loads(seed_path.read_text(encoding="utf-8"))
    targets = [question for question in document["questions"] if question["status"] == "draft" and question["task_type"] in {"ielts_part_2", "listen_and_repeat"}]
    if len(targets) != 4 or sum(len(question["items"]) for question in targets) != 16:
        raise RuntimeError("目标必须仅为现有 4 套 draft、共 16 个提示音频；拒绝批量扩展")
    env = read_env()
    storage = create_client(env["SUPABASE_URL"], env["SUPABASE_SECRET_KEY"]).storage.from_("question-prompts")
    generated = 0
    with TemporaryDirectory() as directory:
        for question in targets:
            for item in question["items"]:
                relative = f"{question['slug']}/{item['seq']}.wav"
                local = Path(directory) / f"{question['slug']}-{item['seq']}.wav"
                synthesize(item["prompt_text"], local)
                storage.upload(relative, local.read_bytes(), {"content-type": "audio/wav", "upsert": "true"})
                item["prompt_audio_path"] = f"question-prompts/{relative}"
                generated += 1
            question["prompt_audio_provenance"] = PROVENANCE
            question["status"] = "published"
    validate_document(document)
    seed_path.write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"已生成并上传 {generated} 个本地 TTS 提示音频，4 套 draft 已标记 published；来源/审题信息已写入 seed")

if __name__ == "__main__":
    main()
