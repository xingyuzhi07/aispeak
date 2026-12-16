-- 上传前允许元数据占位，submit 才补齐真实大小、SHA-256 与分析时长。
alter table public.recordings add column upload_status text not null default 'pending_upload'
  check (upload_status in ('pending_upload','uploaded','deleted'));
alter table public.recordings alter column byte_size drop not null;
alter table public.recordings alter column duration_ms drop not null;
alter table public.recordings alter column sha256 drop not null;
alter table public.recordings add constraint recordings_byte_size_valid check (byte_size is null or (byte_size > 0 and byte_size <= 26214400));
alter table public.recordings add constraint recordings_duration_valid check (duration_ms is null or duration_ms > 0);
