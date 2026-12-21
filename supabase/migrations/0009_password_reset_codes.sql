-- Allow the same hashed verification-code table to issue password reset codes.
alter table public.email_verification_codes drop constraint if exists email_verification_codes_purpose_check;
alter table public.email_verification_codes
  add constraint email_verification_codes_purpose_check check (purpose in ('signup', 'reset'));
