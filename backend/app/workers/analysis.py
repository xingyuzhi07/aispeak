import asyncio
import json
import random
from pathlib import Path
import asyncpg
from arq import Retry, cron
from arq.connections import ArqRedis, RedisSettings
from app.core.config import get_settings
from app.core.supabase import get_admin_supabase
from app.integrations.deepseek import DeepSeekAnalyzer, RetryableUpstreamError
from app.services.audio import inspect_audio
from app.services.rag import EmbeddingClient, RagService, build_retrieval_query
from app.services.scoring import ielts_practice_estimate, objective_metrics, validate_candidate
from app.services.quotas import analysis_daily_limit_reached, daily_analysis_usage
from app.services.transcription import FasterWhisperAsrAdapter
from app.services.analytics import anonymous_key, record_event

async def mark_job_succeeded(db, job_id) -> None:
    await db.execute("update public.analysis_jobs set status='succeeded',locked_at=null,last_error_code=null,updated_at=now() where id=$1", job_id)

async def load_bundle(db, session_id: str):
    session = await db.fetchrow("select * from public.practice_sessions where id=$1", session_id)
    if session is None:
        return None
    question = await db.fetchrow("select * from public.questions where id=$1", session["question_id"])
    responses = await db.fetch("select * from public.responses where session_id=$1 order by seq", session_id)
    recordings = await db.fetch("select r.* from public.recordings r join public.responses p on p.id=r.response_id where p.session_id=$1", session_id)
    return session, question, responses, recordings

async def analyze_session(ctx, session_id: str) -> None:
    settings = get_settings()
    db = await asyncpg.connect(settings.database_url)
    ctx["rag"].db = db
    try:
        job = await db.fetchrow(
            """update public.analysis_jobs set status='running',locked_at=now(),attempt_count=attempt_count+1,updated_at=now()
               where session_id=$1 and job_type='analyze_session' and status in ('queued','failed')
                 and attempt_count < max_attempts
                 and not exists (select 1 from public.responses where session_id=$1 and status <> 'submitted')
               returning id,attempt_count,max_attempts""",
            session_id,
        )
        if job is None:
            return
        try:
            async with ctx["lock"].lock(f"analysis:{session_id}", timeout=90):
                if await db.fetchval("select id from public.reports where session_id=$1", session_id):
                    await mark_job_succeeded(db, job["id"])
                    return
                bundle = await load_bundle(db, session_id)
                if bundle is None:
                    await mark_job_succeeded(db, job["id"])
                    return
                session, question, responses, recordings = bundle
                recording_by_response = {row["response_id"]: row for row in recordings}
                transcripts = []
                metrics_items = []
                for response in responses:
                    recording = recording_by_response.get(response["id"])
                    if recording is None:
                        typed = (response["transcript"] or "").strip()
                        if not typed:
                            raise ValueError("Submitted response has no recording or text")
                        metrics = objective_metrics(0, typed)
                        transcripts.append(typed)
                        metrics_items.append(metrics)
                        await db.execute(
                            "update public.responses set transcript=$1,transcript_source='text',metrics=$2::jsonb,status='transcribed' where id=$3",
                            typed, json.dumps(metrics), response["id"],
                        )
                        continue
                    if recording["upload_status"] == "deleted":
                        await db.execute("update public.practice_sessions set status='cancelled',updated_at=now() where id=$1", session_id)
                        await mark_job_succeeded(db, job["id"])
                        return
                    content = await asyncio.to_thread(ctx["storage"].from_("recordings").download, recording["storage_path"])
                    quality = await inspect_audio(content, Path(recording["storage_path"]).suffix)
                    if not quality.scorable:
                        await db.execute("update public.practice_sessions set status='unscorable',failure_code=$2,updated_at=now() where id=$1", session_id, quality.reason)
                        await db.execute("update public.responses set status='unscorable' where id=$1", response["id"])
                        await mark_job_succeeded(db, job["id"])
                        return
                    transcript = response["transcript"] or await ctx["transcripts"].transcribe(content, Path(recording["storage_path"]).suffix)
                    if not transcript.strip():
                        await db.execute("update public.practice_sessions set status='unscorable',failure_code='empty_transcript',updated_at=now() where id=$1", session_id)
                        await db.execute("update public.responses set status='unscorable' where id=$1", response["id"])
                        await mark_job_succeeded(db, job["id"])
                        return
                    metrics = objective_metrics(quality.duration_ms, transcript)
                    transcripts.append(transcript.strip())
                    metrics_items.append(metrics)
                    await db.execute("update public.responses set transcript=$1,transcript_source=$2,metrics=$3::jsonb,status='transcribed' where id=$4", transcript, "moss" if response["transcript"] else "faster_whisper", json.dumps(metrics), response["id"])
                    await db.execute("update public.recordings set duration_ms=$1 where id=$2", quality.duration_ms, recording["id"])
                if analysis_daily_limit_reached(await daily_analysis_usage(db)):
                    await db.execute("update public.practice_sessions set status='failed',failure_code='daily_budget_exceeded',updated_at=now() where id=$1", session_id)
                    await db.execute("update public.analysis_jobs set status='dead',last_error_code='daily_budget_exceeded',updated_at=now() where id=$1", job["id"])
                    return
                final_transcript = "\n".join(transcripts)
                total_duration = sum(item["duration_ms"] for item in metrics_items)
                metrics = objective_metrics(total_duration, final_transcript)
                rubric = json.loads(Path(__file__).resolve().parents[1].joinpath("rubrics", f"{session['rubric_version']}.json").read_text(encoding="utf-8"))
                chunks = await ctx["rag"].retrieve(
                    query_text=build_retrieval_query(question["exam"], question["task_type"]),
                    model_name=settings.embedding_model, exam=question["exam"], task_type=question["task_type"], limit=6,
                )
                allowed = {str(chunk["id"]) for chunk in chunks}
                usage = {"model": settings.deepseek_model, "input_tokens": 0, "output_tokens": 0}
                try:
                    candidate, usage = await ctx["deepseek"].analyze(
                        rubric=rubric, transcript=final_transcript, contexts=chunks, metrics=metrics,
                        exam=question["exam"], task_type=question["task_type"],
                    )
                    validate_candidate(candidate, final_transcript, allowed)
                except ValueError as validation_error:
                    candidate, repair_usage = await ctx["deepseek"].analyze(
                        rubric=rubric, transcript=final_transcript, contexts=chunks, metrics=metrics,
                        exam=question["exam"], task_type=question["task_type"], repair_note=str(validation_error),
                    )
                    validate_candidate(candidate, final_transcript, allowed)
                    usage = {
                        "model": repair_usage["model"],
                        "input_tokens": (usage["input_tokens"] or 0) + (repair_usage["input_tokens"] or 0),
                        "output_tokens": (usage["output_tokens"] or 0) + (repair_usage["output_tokens"] or 0),
                    }
                scope = "single_response" if len(responses) == 1 else "task_set"
                raw_score = candidate.raw_score_estimate if scope == "single_response" else None
                if question["exam"] == "ielts":
                    scores = [float(item["score"]) for item in candidate.dimensions if isinstance(item.get("score"), (int, float))]
                    raw_score = ielts_practice_estimate(scores) if len(scores) == 4 else None
                citations = [{"id": str(chunk["id"]), "title": chunk["document_title"], "source_url": chunk["source_url"], "rubric_version": chunk["rubric_version"], "score": chunk["score"]} for chunk in chunks]
                async with db.transaction():
                    await db.execute(
                        """insert into public.reports (
                             session_id,schema_version,scope,raw_score_estimate,section_band_estimate,confidence,metrics,dimensions,strengths,improvements,citations,unassessed_dimensions,prompt_version,rubric_version,model_id,model_version
                           ) values ($1,'report.v1',$2,$3,null,$4,$5::jsonb,$6::jsonb,$7::jsonb,$8::jsonb,$9::jsonb,$10,$11,$12,$13,$14)""",
                        session_id, scope, raw_score, candidate.confidence, json.dumps(metrics), json.dumps(candidate.dimensions, ensure_ascii=False),
                        json.dumps([item.model_dump() for item in candidate.strengths], ensure_ascii=False),
                        json.dumps([item.model_dump() for item in candidate.improvements], ensure_ascii=False), json.dumps(citations, ensure_ascii=False),
                        candidate.unassessed_dimensions, session["prompt_version"], session["rubric_version"], settings.deepseek_model, usage["model"],
                    )
                    await db.execute(
                        """insert into public.usage_events (user_id,session_id,provider,event_type,quantity,unit,provider_usage)
                           values ($1,$2,'deepseek','analysis',$3,'tokens',$4::jsonb)""",
                        session["user_id"], session_id, (usage["input_tokens"] or 0) + (usage["output_tokens"] or 0), json.dumps(usage),
                    )
                    await db.execute("update public.practice_sessions set status='completed',completed_at=now(),updated_at=now() where id=$1", session_id)
                    await db.execute("update public.responses set status='scored' where session_id=$1", session_id)
                await record_event(db, user_id=session["user_id"], event_name="report_completed", anonymous_user_key=anonymous_key(session["user_id"]), properties={"exam": question["exam"], "task_type": question["task_type"], "model_version": usage["model"], "rubric_version": session["rubric_version"], "prompt_version": session["prompt_version"]})
                await mark_job_succeeded(db, job["id"])
        except RetryableUpstreamError as exc:
            if job["attempt_count"] >= job["max_attempts"]:
                await db.execute("update public.analysis_jobs set status='dead',last_error_code=$2,updated_at=now() where id=$1", job["id"], type(exc).__name__)
                await db.execute("update public.practice_sessions set status='failed',failure_code=$2,updated_at=now() where id=$1", session_id, type(exc).__name__)
                return
            await db.execute("update public.analysis_jobs set status='queued',locked_at=null,last_error_code=$2,updated_at=now() where id=$1", job["id"], type(exc).__name__)
            raise Retry(defer=min(60, 2 ** job["attempt_count"]) + random.random()) from exc
        except Exception as exc:
            await db.execute("update public.analysis_jobs set status='dead',last_error_code=$2,updated_at=now() where id=$1", job["id"], type(exc).__name__)
            await db.execute("update public.practice_sessions set status='failed',failure_code=$2,updated_at=now() where id=$1", session_id, type(exc).__name__)
            raise
    finally:
        await db.close()

async def reconcile_queued_jobs(ctx) -> None:
    settings = get_settings()
    db = await asyncpg.connect(settings.database_url)
    try:
        rows = await db.fetch("select id,session_id,attempt_count from public.analysis_jobs where status='queued' and run_after <= now()")
        for row in rows:
            await ctx["arq"].enqueue_job("analyze_session", str(row["session_id"]), _job_id=f"{row['id']}:attempt:{row['attempt_count'] + 1}")
    finally:
        await db.close()

async def cleanup_expired_recordings(ctx, only_recording_id: str | None = None) -> None:
    settings = get_settings()
    db = await asyncpg.connect(settings.database_url)
    try:
        rows = await db.fetch("select id,storage_path from public.recordings where deleted_at is null and expires_at <= now() and ($1::uuid is null or id=$1) order by expires_at limit 100", only_recording_id)
        for row in rows:
            try:
                await asyncio.to_thread(ctx["storage"].from_("recordings").remove, [row["storage_path"]])
            except Exception as exc:
                print(f"Expired recording cleanup deferred: {type(exc).__name__}")
                continue
            async with db.transaction():
                await db.execute("update public.recordings set upload_status='deleted',deleted_at=now() where id=$1 and deleted_at is null", row["id"])
                await db.execute("update public.practice_sessions set status='cancelled',updated_at=now() where id=(select session_id from public.responses where id=(select response_id from public.recordings where id=$1)) and status in ('processing','submitted','uploading')", row["id"])
    finally:
        await db.close()

async def cleanup_verification_data(ctx) -> None:
    settings = get_settings()
    db = await asyncpg.connect(settings.database_url)
    try:
        await db.execute(
            "delete from public.email_verification_codes where expires_at < now() - interval '1 day' or consumed_at < now() - interval '1 day'"
        )
        days = int(settings.unverified_account_cleanup_days or 0)
        if days <= 0:
            return
        rows = await db.fetch(
            """select u.id from auth.users u
               where u.email_confirmed_at is null
                 and u.deleted_at is null
                 and u.created_at < now() - make_interval(days => $1)
                 and not exists (select 1 from public.practice_sessions s where s.user_id = u.id)
                 and not exists (
                   select 1 from public.email_verification_codes c
                   where c.user_id = u.id and c.created_at > now() - interval '1 day'
                 )
               order by u.created_at asc
               limit 25""",
            days,
        )
        admin = ctx.get("admin")
        if admin is None:
            return
        for row in rows:
            try:
                await asyncio.to_thread(admin.auth.admin.delete_user, str(row["id"]))
            except Exception as exc:
                print(f"Unverified account cleanup deferred: {type(exc).__name__}")
    finally:
        await db.close()

async def startup(ctx) -> None:
    settings = get_settings()
    ctx["admin"] = get_admin_supabase()
    ctx["storage"] = ctx["admin"].storage
    ctx["transcripts"] = FasterWhisperAsrAdapter(settings.whisper_model_path)
    ctx["deepseek"] = DeepSeekAnalyzer(settings.deepseek_api_key, settings.deepseek_base_url, settings.deepseek_model)
    ctx["rag"] = RagService(None, EmbeddingClient(settings.embedding_api_key, settings.embedding_base_url, settings.embedding_model, settings.embedding_dim))
    ctx["lock"] = ArqRedis.from_url(settings.redis_url)
    ctx["arq"] = ctx["lock"]

async def shutdown(ctx) -> None:
    if "lock" in ctx:
        await ctx["lock"].close()

class WorkerSettings:
    functions = [analyze_session]
    cron_jobs = [cron(reconcile_queued_jobs, second={0, 30}), cron(cleanup_expired_recordings, hour=3, minute=17), cron(cleanup_verification_data, minute=7)]
    on_startup = startup
    on_shutdown = shutdown
    redis_settings = RedisSettings.from_dsn(get_settings().redis_url)
    max_jobs = 10
    job_timeout = 90
