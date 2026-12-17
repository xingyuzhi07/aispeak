-- Preserve account-deletion audit after the auth user is removed.
alter table public.admin_audit_logs alter column admin_id drop not null;
alter table public.admin_audit_logs drop constraint if exists admin_audit_logs_admin_id_fkey;
alter table public.admin_audit_logs
  add constraint admin_audit_logs_admin_id_fkey
  foreign key (admin_id) references auth.users(id) on delete set null;
