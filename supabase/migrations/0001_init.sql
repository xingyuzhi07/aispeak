-- P0 核心结构、向量检索函数与 RLS；所有业务写入由 FastAPI 按 user_id 执行。
create schema if not exists extensions;
create extension if not exists vector with schema extensions;
create extension if not exists pg_trgm with schema extensions;

create table public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  nickname text,
  target_exam text check (target_exam in ('ielts','toefl')),
  target_band numeric(2,1) check (target_band between 0 and 9),
  exam_date date,
  feedback_language text not null default 'zh-CN',
  role text not null default 'user' check (role in ('user','admin')),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table public.questions (
  id uuid primary key default gen_random_uuid(),
  exam text not null check (exam in ('ielts','toefl')),
  exam_version text not null check (exam_version in ('ielts_current','toefl_2026','legacy_2025')),
  task_type text not null check (task_type in ('ielts_part_1','ielts_part_2','ielts_part_3','listen_and_repeat','take_an_interview')),
  slug text not null unique,
  title text not null,
  topic text not null,
  difficulty smallint not null check (difficulty between 1 and 5),
  instructions jsonb not null default '{}'::jsonb,
  reference_answer text,
  scoring_points jsonb not null default '[]'::jsonb,
  rubric_version text not null,
  content_version integer not null default 1,
  source text not null,
  license text not null,
  status text not null default 'draft' check (status in ('draft','published','archived')),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table public.question_items (
  id uuid primary key default gen_random_uuid(),
  question_id uuid not null references public.questions(id) on delete cascade,
  seq integer not null,
  prompt_text text not null,
  prompt_audio_path text,
  expected_text text,
  prep_seconds integer not null default 0 check (prep_seconds >= 0),
  speak_seconds integer not null check (speak_seconds between 1 and 300),
  unique(question_id, seq)
);

create table public.practice_sessions (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  question_id uuid not null references public.questions(id),
  retry_of_session_id uuid references public.practice_sessions(id),
  mode text not null check (mode in ('strict','guided','free_chat')),
  status text not null default 'draft' check (status in ('draft','ready','preparing','recording','uploading','submitted','processing','completed','failed','cancelled','interrupted','unscorable')),
  provider_session_id text,
  rules_snapshot jsonb not null,
  rubric_version text not null,
  prompt_version text not null,
  idempotency_key text not null,
  failure_code text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  completed_at timestamptz,
  unique(user_id, idempotency_key)
);

create table public.responses (
  id uuid primary key default gen_random_uuid(),
  session_id uuid not null references public.practice_sessions(id) on delete cascade,
  question_item_id uuid not null references public.question_items(id),
  seq integer not null,
  status text not null default 'draft' check (status in ('draft','recording','uploaded','submitted','transcribed','scored','unscorable','failed')),
  transcript text,
  transcript_source text,
  metrics jsonb not null default '{}'::jsonb,
  submitted_at timestamptz,
  unique(session_id, question_item_id),
  unique(session_id, seq)
);

create table public.recordings (
  id uuid primary key default gen_random_uuid(),
  response_id uuid not null unique references public.responses(id) on delete cascade,
  storage_bucket text not null default 'recordings',
  storage_path text not null unique,
  mime_type text not null,
  byte_size bigint not null check (byte_size > 0 and byte_size <= 26214400),
  duration_ms integer not null check (duration_ms > 0),
  sha256 text not null,
  expires_at timestamptz not null,
  deleted_at timestamptz,
  created_at timestamptz not null default now()
);

create table public.turns (
  id uuid primary key default gen_random_uuid(),
  session_id uuid not null references public.practice_sessions(id) on delete cascade,
  provider_turn_id text,
  role text not null check (role in ('user','assistant')),
  seq integer not null,
  text text not null,
  is_final boolean not null default false,
  revision integer not null default 0,
  created_at timestamptz not null default now(),
  unique(session_id, seq, revision)
);

create table public.reports (
  id uuid primary key default gen_random_uuid(),
  session_id uuid not null unique references public.practice_sessions(id) on delete cascade,
  schema_version text not null,
  scope text not null check (scope in ('single_response','task_set','full_section')),
  raw_score_estimate numeric(5,2),
  section_band_estimate numeric(3,1),
  confidence text not null check (confidence in ('low','medium','high')),
  metrics jsonb not null default '{}'::jsonb,
  dimensions jsonb not null default '[]'::jsonb,
  strengths jsonb not null default '[]'::jsonb,
  improvements jsonb not null default '[]'::jsonb,
  citations jsonb not null default '[]'::jsonb,
  unassessed_dimensions text[] not null default '{}',
  prompt_version text not null,
  rubric_version text not null,
  model_id text not null,
  model_version text,
  created_at timestamptz not null default now()
);

create table public.analysis_jobs (
  id uuid primary key default gen_random_uuid(),
  session_id uuid not null references public.practice_sessions(id) on delete cascade,
  job_type text not null check (job_type in ('analyze_session','delete_recording')),
  status text not null default 'queued' check (status in ('queued','running','succeeded','failed','dead')),
  attempt_count integer not null default 0,
  max_attempts integer not null default 4,
  run_after timestamptz not null default now(),
  locked_at timestamptz,
  last_error_code text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique(session_id, job_type)
);

create table public.usage_events (
  id bigint generated always as identity primary key,
  user_id uuid not null references auth.users(id) on delete cascade,
  session_id uuid references public.practice_sessions(id) on delete set null,
  provider text not null,
  event_type text not null,
  quantity numeric(18,4) not null,
  unit text not null,
  cost numeric(18,8),
  currency text,
  provider_usage jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);
create index usage_events_user_created_idx on public.usage_events(user_id, created_at desc);
create index usage_events_session_idx on public.usage_events(session_id) where session_id is not null;

create table public.admin_audit_logs (
  id bigint generated always as identity primary key,
  admin_id uuid not null references auth.users(id),
  action text not null,
  target_type text not null,
  target_id text not null,
  detail jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);

create table public.knowledge_documents (
  id uuid primary key default gen_random_uuid(),
  title text not null,
  source_url text,
  license text not null,
  exam text,
  task_type text,
  rubric_version text,
  checksum text not null,
  status text not null default 'active' check (status in ('active','inactive')),
  effective_from date,
  created_at timestamptz not null default now(),
  unique(checksum, rubric_version)
);

create table public.knowledge_chunks (
  id uuid primary key default gen_random_uuid(),
  document_id uuid not null references public.knowledge_documents(id) on delete cascade,
  chunk_index integer not null,
  content text not null,
  metadata jsonb not null default '{}'::jsonb,
  content_hash text not null unique,
  embedding_model text not null,
  embedding extensions.vector(1024) not null,
  unique(document_id, chunk_index)
);
create index knowledge_chunks_content_trgm on public.knowledge_chunks using gin (content extensions.gin_trgm_ops);
create index practice_sessions_user_created_idx on public.practice_sessions(user_id, created_at desc);
create index analysis_jobs_claim_idx on public.analysis_jobs(status, run_after);
-- 小数据阶段使用顺序扫描；完成首批入库与召回验证后再创建 HNSW。

create or replace function public.match_knowledge_chunks(
  query_text text,
  query_embedding extensions.vector(1024),
  model_name text,
  filter_exam text,
  filter_task text,
  match_count integer default 6
)
returns table(id uuid, content text, metadata jsonb, document_title text, source_url text, rubric_version text, score double precision)
language sql stable security invoker
set search_path = public, extensions, pg_temp
as $$
  with semantic as (
    select c.id, row_number() over (order by c.embedding <=> query_embedding) as rank
    from public.knowledge_chunks c
    join public.knowledge_documents d on d.id = c.document_id
    where c.embedding_model = model_name and d.status = 'active'
      and (filter_exam is null or d.exam = filter_exam or d.exam is null)
      and (filter_task is null or d.task_type = filter_task or d.task_type is null)
    order by c.embedding <=> query_embedding limit 20
  ),
  lexical as (
    select c.id, row_number() over (order by similarity(c.content, query_text) desc) as rank
    from public.knowledge_chunks c
    join public.knowledge_documents d on d.id = c.document_id
    where length(query_text) >= 2 and c.content % query_text
      and c.embedding_model = model_name and d.status = 'active'
      and (filter_exam is null or d.exam = filter_exam or d.exam is null)
      and (filter_task is null or d.task_type = filter_task or d.task_type is null)
    order by similarity(c.content, query_text) desc limit 20
  ),
  fused as (
    select coalesce(s.id, l.id) as id,
      coalesce(1.0 / (60 + s.rank), 0) + coalesce(1.0 / (60 + l.rank), 0) as score
    from semantic s full outer join lexical l on l.id = s.id
  )
  select c.id, c.content, c.metadata, d.title, d.source_url, d.rubric_version, f.score::double precision
  from fused f
  join public.knowledge_chunks c on c.id = f.id
  join public.knowledge_documents d on d.id = c.document_id
  order by f.score desc limit least(match_count, 10);
$$;
revoke all on function public.match_knowledge_chunks(text, extensions.vector, text, text, text, integer) from public, anon, authenticated;

alter table public.profiles enable row level security;
alter table public.questions enable row level security;
alter table public.question_items enable row level security;
alter table public.practice_sessions enable row level security;
alter table public.responses enable row level security;
alter table public.recordings enable row level security;
alter table public.turns enable row level security;
alter table public.reports enable row level security;
alter table public.analysis_jobs enable row level security;
alter table public.usage_events enable row level security;
alter table public.admin_audit_logs enable row level security;
alter table public.knowledge_documents enable row level security;
alter table public.knowledge_chunks enable row level security;

create policy profiles_select_own on public.profiles for select to authenticated using ((select auth.uid()) = id);
create policy sessions_select_own on public.practice_sessions for select to authenticated using ((select auth.uid()) = user_id);
create policy responses_select_own on public.responses for select to authenticated using (
  exists (select 1 from public.practice_sessions s where s.id = session_id and s.user_id = (select auth.uid()))
);
create policy reports_select_own on public.reports for select to authenticated using (
  exists (select 1 from public.practice_sessions s where s.id = session_id and s.user_id = (select auth.uid()))
);

revoke all on all tables in schema public from anon, authenticated;
