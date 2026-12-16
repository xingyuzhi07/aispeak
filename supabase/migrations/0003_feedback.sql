-- 报告可用性反馈；生产写入仍经 FastAPI，RLS 作为纵深防御。
create table public.report_feedback (
  id uuid primary key default gen_random_uuid(),
  report_id uuid not null references public.reports(id) on delete cascade,
  user_id uuid not null references auth.users(id) on delete cascade,
  rating smallint not null check (rating between 1 and 5),
  comment text,
  created_at timestamptz not null default now()
);

alter table public.report_feedback enable row level security;
create policy report_feedback_select_own on public.report_feedback
  for select to authenticated using ((select auth.uid()) = user_id);
create policy report_feedback_insert_own on public.report_feedback
  for insert to authenticated with check ((select auth.uid()) = user_id);
revoke all on public.report_feedback from anon, authenticated;
