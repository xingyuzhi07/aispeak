-- Published self-authored prompt audio is public content, never user recordings.
insert into storage.buckets (id,name,public,file_size_limit,allowed_mime_types)
values ('question-prompts','question-prompts',true,10485760,array['audio/wav','audio/mpeg','audio/ogg'])
on conflict (id) do update set
  public = true,
  file_size_limit = excluded.file_size_limit,
  allowed_mime_types = excluded.allowed_mime_types;
