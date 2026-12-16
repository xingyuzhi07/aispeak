from typing import Literal
from uuid import UUID
import asyncpg
from fastapi import APIRouter, HTTPException, Query
from app.core.config import get_settings
from app.core.json_values import parse_json
from app.core.security import CurrentUserDep

router = APIRouter(prefix="/questions", tags=["questions"])

async def connection() -> asyncpg.Connection:
    return await asyncpg.connect(get_settings().database_url)

def serialize_question(row: dict, items: list[dict]) -> dict:
    return {
        "id": str(row["id"]),
        "exam": row["exam"],
        "exam_version": row["exam_version"],
        "task_type": row["task_type"],
        "title": row["title"],
        "topic": row["topic"],
        "difficulty": row["difficulty"],
        "instructions": parse_json(row["instructions"]),
        "scoring_points": parse_json(row["scoring_points"]),
        "rubric_version": row["rubric_version"],
        "content_version": row["content_version"],
        "source": row["source"],
        "license": row["license"],
        "items": [{"seq": item["seq"], "prompt_text": item["prompt_text"], "prompt_audio_path": item["prompt_audio_path"], "prep_seconds": item["prep_seconds"], "speak_seconds": item["speak_seconds"]} for item in items],
    }

@router.get("", response_model=None)
async def list_questions(
    current_user: CurrentUserDep,
    exam: Literal["ielts", "toefl"] | None = None,
    task_type: Literal["ielts_part_1", "ielts_part_2", "ielts_part_3", "listen_and_repeat", "take_an_interview"] | None = None,
    topic: str | None = None,
    difficulty: int | None = Query(default=None, ge=1, le=5),
    cursor: UUID | None = None,
    limit: int = Query(default=20, ge=1, le=20),
) -> dict:
    clauses = ["status='published'"]
    values: list = []
    if exam:
        clauses.append("exam_version=$1")
        values.append("toefl_2026" if exam == "toefl" else "ielts_current")
        clauses.append(f"exam=${len(values) + 1}")
        values.append(exam)
    else:
        clauses.append("exam_version in ('ielts_current','toefl_2026')")
    if task_type:
        clauses.append(f"task_type=${len(values) + 1}")
        values.append(task_type)
    if topic:
        clauses.append(f"topic=${len(values) + 1}")
        values.append(topic)
    if difficulty:
        clauses.append(f"difficulty=${len(values) + 1}")
        values.append(difficulty)
    if cursor:
        clauses.append(f"id>${len(values) + 1}")
        values.append(cursor)
    values.append(limit)
    db = await connection()
    try:
        rows = await db.fetch(
            f"select id,exam,exam_version,task_type,title,topic,difficulty,instructions,scoring_points,rubric_version,content_version,source,license from public.questions where {' and '.join(clauses)} order by id limit ${len(values)}",
            *values,
        )
        result = []
        for row in rows:
            items = await db.fetch("select seq,prompt_text,prompt_audio_path,prep_seconds,speak_seconds from public.question_items where question_id=$1 order by seq", row["id"])
            result.append(serialize_question(dict(row), [dict(item) for item in items]))
        return {"questions": result, "next_cursor": str(rows[-1]["id"]) if len(rows) == limit else None}
    finally:
        await db.close()

@router.get("/{question_id}", response_model=None)
async def get_question(question_id: UUID, current_user: CurrentUserDep) -> dict:
    db = await connection()
    try:
        row = await db.fetchrow(
            "select id,exam,exam_version,task_type,title,topic,difficulty,instructions,scoring_points,rubric_version,content_version,source,license from public.questions where id=$1 and status='published' and exam_version in ('ielts_current','toefl_2026')",
            question_id,
        )
        if row is None:
            raise HTTPException(404, "Question not found")
        items = await db.fetch("select seq,prompt_text,prompt_audio_path,prep_seconds,speak_seconds from public.question_items where question_id=$1 order by seq", question_id)
        return serialize_question(dict(row), [dict(item) for item in items])
    finally:
        await db.close()
