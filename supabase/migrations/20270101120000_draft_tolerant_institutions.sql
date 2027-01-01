-- Draft catalogue rows are saved before the source and website are known, so
-- the website check must accept an empty value until the record is submitted.
alter table public.institutions drop constraint if exists institutions_website_check;
alter table public.institutions
  add constraint institutions_website_check
  check (website = '' or website ~ '^https://');
