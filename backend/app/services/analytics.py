import hashlib
import json
from uuid import UUID

ALLOWED_PROPERTIES = {"exam", "task_type", "mode", "content_version", "prompt_version", "rubric_version", "model_version", "latency_ms", "failure_code"}

def anonymous_key(user_id: UUID) -> str:
    return hashlib.sha256(f"{user_id}:aispeak".encode()).hexdigest()[:24]

async def record_event(db, *, user_id: UUID, event_name: str, anonymous_user_key: str, properties: dict | None = None) -> None:
    safe = {key: value for key, value in (properties or {}).items() if key in ALLOWED_PROPERTIES and isinstance(value, (str, int, float, bool, type(None)))}
    await db.execute(
        "insert into public.analytics_events (user_id,anonymous_user_key,event_name,properties) values ($1,$2,$3,$4::jsonb)",
        user_id, anonymous_user_key, event_name, json.dumps(safe, ensure_ascii=False),
    )
