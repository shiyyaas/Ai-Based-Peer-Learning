-- Draft catalogue rows are saved before the source and website are known, so
-- the website check must accept an empty value until the record is submitted.
-- Verified rows are publicly readable, so they must carry a real HTTPS address:
-- only draft and pending rows may leave it blank.
alter table public.institutions drop constraint if exists institutions_website_check;
alter table public.institutions
  add constraint institutions_website_check
  check (
    website ~ '^https://[^[:space:]/]+[^[:space:]]*$'
    or (website = '' and status in ('draft', 'pending_review'))
  );
