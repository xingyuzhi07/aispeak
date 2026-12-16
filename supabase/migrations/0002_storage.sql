-- 私有录音桶与本人目录策略；服务端 secret 仍须校验会话归属。
insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('recordings', 'recordings', false, 26214400, array['audio/webm','audio/ogg','audio/wav','audio/mpeg'])
on conflict (id) do update set
  public = false,
  file_size_limit = excluded.file_size_limit,
  allowed_mime_types = excluded.allowed_mime_types;

drop policy if exists recordings_insert_own_folder on storage.objects;
create policy recordings_insert_own_folder on storage.objects
  for insert to authenticated with check (
    bucket_id = 'recordings'
    and (storage.foldername(name))[1] = (select auth.uid())::text
  );

drop policy if exists recordings_select_own_folder on storage.objects;
create policy recordings_select_own_folder on storage.objects
  for select to authenticated using (
    bucket_id = 'recordings'
    and (storage.foldername(name))[1] = (select auth.uid())::text
  );
