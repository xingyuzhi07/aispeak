"""Validate and import all question seeds in one transaction."""
import asyncio
import json
from pathlib import Path
import asyncpg
from validate_questions import ROOT, validate_document

def database_url() -> str:
    for raw in (ROOT / "backend/.env").read_text(encoding="utf-8").splitlines():
        if raw.startswith("DATABASE_URL="):
            return raw.split("=", 1)[1].strip().strip('"').strip("'")
    raise RuntimeError("DATABASE_URL 缺失")

async def main() -> None:
    document = json.loads((ROOT / "data/questions_seed.json").read_text(encoding="utf-8"))
    questions = validate_document(document)
    connection = await asyncpg.connect(database_url())
    try:
        async with connection.transaction():
            for question in questions:
                instructions = dict(question["instructions"])
                if question.get("prompt_audio_provenance"):
                    instructions["prompt_audio_provenance"] = question["prompt_audio_provenance"]
                row = await connection.fetchrow(
                    """insert into public.questions (
                         exam, exam_version, task_type, slug, title, topic, difficulty,
                         instructions, reference_answer, scoring_points, rubric_version,
                         content_version, source, license, status
                       ) values ($1,$2,$3,$4,$5,$6,$7,$8::jsonb,$9,$10::jsonb,$11,$12,$13,$14,$15)
                       on conflict (slug) do update set
                         exam=excluded.exam, exam_version=excluded.exam_version,
                         task_type=excluded.task_type, title=excluded.title,
                         topic=excluded.topic, difficulty=excluded.difficulty,
                         instructions=excluded.instructions,
                         reference_answer=excluded.reference_answer,
                         scoring_points=excluded.scoring_points,
                         rubric_version=excluded.rubric_version,
                         content_version=excluded.content_version,
                         source=excluded.source, license=excluded.license,
                         status=excluded.status, updated_at=now()
                       returning id""",
                    question["exam"], question["exam_version"], question["task_type"],
                    question["slug"], question["title"], question["topic"], question["difficulty"],
                    json.dumps(instructions, ensure_ascii=False), question["reference_answer"],
                    json.dumps(question["scoring_points"], ensure_ascii=False), question["rubric_version"],
                    question["content_version"], question["source"], question["license"], question["status"],
                )
                for item in question["items"]:
                    await connection.execute(
                        """insert into public.question_items (
                             question_id, seq, prompt_text, prompt_audio_path, expected_text, prep_seconds, speak_seconds
                           ) values ($1,$2,$3,$4,$5,$6,$7)
                           on conflict (question_id,seq) do update set
                             prompt_text=excluded.prompt_text,prompt_audio_path=excluded.prompt_audio_path,
                             expected_text=excluded.expected_text,prep_seconds=excluded.prep_seconds,speak_seconds=excluded.speak_seconds""",
                        row["id"], item["seq"], item["prompt_text"], item.get("prompt_audio_path"),
                        item.get("expected_text"), item["prep_seconds"], item["speak_seconds"],
                    )
                await connection.execute(
                    """delete from public.question_items q
                       where q.question_id=$1 and q.seq <> all($2::int[])
                         and not exists (select 1 from public.responses r where r.question_item_id=q.id)""",
                    row["id"], [item["seq"] for item in question["items"]],
                )
        print(f"题库导入完成：{len(questions)} 套；事务已提交")
    finally:
        await connection.close()

if __name__ == "__main__":
    asyncio.run(main())
