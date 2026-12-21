-- Backend-issued email verification codes for real SMTP delivery.
-- Only HMAC hashes are stored; rows are service-side only and never exposed to browser clients.
create table if not exists public.email_verification_codes (
  id bigint generated always as identity primary key,
  user_id uuid not null references auth.users(id) on delete cascade,
  purpose text not null default 'signup' check (purpose in ('signup')),
  code_hash text not null,
  attempts smallint not null default 0 check (attempts >= 0),
  expires_at timestamptz not null,
  consumed_at timestamptz,
  created_at timestamptz not null default now()
);

create index if not exists email_verification_codes_user_created_idx
  on public.email_verification_codes(user_id, purpose, created_at desc);

alter table public.email_verification_codes enable row level security;
revoke all on public.email_verification_codes from anon, authenticated;
