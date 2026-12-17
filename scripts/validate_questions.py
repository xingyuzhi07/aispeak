"""Validate self-authored question seeds before any database write."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TASKS = {"ielts_part_1", "ielts_part_2", "ielts_part_3", "listen_and_repeat", "take_an_interview"}

def validate_document(document: dict) -> list[dict]:
    questions = document.get("questions")
    if not isinstance(questions, list) or not questions:
        raise ValueError("questions 必须是非空数组")
    slugs: set[str] = set()
    for question in questions:
        slug = question.get("slug", "<missing>")
        def require(condition: bool, field: str) -> None:
            if not condition:
                raise ValueError(f"{slug}.{field} 校验失败")
        require(slug not in slugs, "slug 唯一")
        slugs.add(slug)
        require(question.get("task_type") in TASKS, "task_type")
        require(question.get("exam") in {"ielts", "toefl"}, "exam")
        require(question.get("exam_version") in {"ielts_current", "toefl_2026"}, "exam_version")
        require(isinstance(question.get("difficulty"), int) and 1 <= question["difficulty"] <= 5, "difficulty")
        require(bool(question.get("reference_answer", "").strip()), "reference_answer")
        require(question.get("source") == "self-authored", "source")
        require(bool(question.get("license", "").strip()), "license")
        require(bool(question.get("rubric_version", "").strip()), "rubric_version")
        require(question.get("status") in {"draft", "published", "archived"}, "status")
        instructions = question.get("instructions", {})
        require(instructions.get("current") is True, "instructions.current")
        modes = instructions.get("allowed_modes", [])
        require(isinstance(modes, list) and bool(modes), "instructions.allowed_modes")
        require(set(modes) <= {"strict", "guided"}, "instructions.allowed_modes")
        items = question.get("items")
        require(isinstance(items, list) and bool(items), "items")
        if question["task_type"] == "listen_and_repeat":
            require(len(items) == 7, "items 必须为 7 句")
        if question["task_type"] == "take_an_interview":
            require(len(items) == 4, "items 必须为 4 问")
        require([item.get("seq") for item in items] == list(range(1, len(items) + 1)), "items.seq 连续")
        for item in items:
            require(bool(item.get("prompt_text", "").strip()), f"items[{item.get('seq')}].prompt_text")
            require(isinstance(item.get("prep_seconds"), int) and item["prep_seconds"] >= 0, f"items[{item.get('seq')}].prep_seconds")
            require(isinstance(item.get("speak_seconds"), int) and 1 <= item["speak_seconds"] <= 300, f"items[{item.get('seq')}].speak_seconds")
            if question["task_type"] == "take_an_interview":
                require(item["speak_seconds"] == 45, f"items[{item.get('seq')}].speak_seconds 必须为 45")
            if question["status"] == "published" and "strict" in modes:
                require(bool(item.get("prompt_audio_path")), f"items[{item.get('seq')}].prompt_audio_path 为 strict 上架必需")
        if question["status"] == "published" and "strict" in modes:
            provenance = question.get("prompt_audio_provenance", {})
            require(bool(provenance.get("generator")) and bool(provenance.get("source")) and bool(provenance.get("reviewed_by")), "prompt_audio_provenance 生成方式/来源/审题人")
    return questions

def main() -> None:
    document = json.loads((ROOT / "data/questions_seed.json").read_text(encoding="utf-8"))
    questions = validate_document(document)
    published = sum(question["status"] == "published" for question in questions)
    print(f"题库校验通过：{len(questions)} 套；published={published}；draft={len(questions) - published}")

if __name__ == "__main__":
    main()
