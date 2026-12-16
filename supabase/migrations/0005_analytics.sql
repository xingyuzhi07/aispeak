-- 最小匿名事件，禁止原始音频、完整转写、邮箱和自由文本敏感字段。
create table public.analytics_events (
  id bigint generated always as identity primary key,
  user_id uuid references auth.users(id) on delete cascade,
  anonymous_user_key text not null,
  event_name text not null,
  properties jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);
create index analytics_events_user_created_idx on public.analytics_events(user_id, created_at desc);
create index analytics_events_name_created_idx on public.analytics_events(event_name, created_at desc);
alter table public.analytics_events enable row level security;
revoke all on public.analytics_events from anon, authenticated;
