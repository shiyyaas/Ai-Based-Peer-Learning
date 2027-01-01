-- CampusBridge 04: higher-education catalogue, provenance, eligibility rules,
-- verification history and saved programmes.

create table public.data_sources (
  id uuid primary key default gen_random_uuid(),
  title text not null,
  publisher text not null,
  url text not null,
  edition text not null default '',
  academic_year text not null default '',
  retrieved_at date not null default current_date,
  sha256 text,
  licence_note text not null default '',
  is_official boolean not null default true,
  created_at timestamptz not null default now(),
  unique (publisher, title, academic_year)
);

create table public.institutions (
  id uuid primary key default gen_random_uuid(),
  name text not null check (char_length(trim(name)) between 2 and 160),
  short_name text not null default '',
  type public.institution_type not null,
  district text not null,
  state text not null default 'Kerala',
  website text not null check (website ~ '^https://'),
  affiliation text not null default '',
  established_year int check (established_year is null or established_year between 1800 and 2100),
  description text not null default '',
  status public.record_status not null default 'draft',
  source_id uuid references public.data_sources (id) on delete set null,
  academic_year text not null default '',
  verified_at timestamptz,
  expires_at date,
  archived_at timestamptz,
  created_by uuid references public.profiles (id) on delete set null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create unique index institutions_name_district_key on public.institutions (lower(name), lower(district));
create index institutions_district_idx on public.institutions (district);
create index institutions_status_idx on public.institutions (status);
create index institutions_name_trgm on public.institutions using gin (name gin_trgm_ops);

create table public.programmes (
  id uuid primary key default gen_random_uuid(),
  institution_id uuid not null references public.institutions (id) on delete cascade,
  name text not null check (char_length(trim(name)) between 2 and 160),
  level public.programme_level not null,
  field text not null default '',
  duration_months int check (duration_months is null or duration_months between 1 and 120),
  mode public.study_mode not null default 'full_time',
  fee_amount numeric(10, 2) check (fee_amount is null or fee_amount >= 0),
  fee_period text not null default 'per year',
  fee_notes text not null default '',
  seats int check (seats is null or seats > 0),
  description text not null default '',
  status public.record_status not null default 'draft',
  source_id uuid references public.data_sources (id) on delete set null,
  academic_year text not null default '',
  verified_at timestamptz,
  expires_at date,
  archived_at timestamptz,
  created_by uuid references public.profiles (id) on delete set null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create unique index programmes_name_institution_key
  on public.programmes (institution_id, lower(name), academic_year);
create index programmes_institution_idx on public.programmes (institution_id);
create index programmes_status_idx on public.programmes (status);
create index programmes_level_idx on public.programmes (level);
create index programmes_field_idx on public.programmes (field);
create index programmes_name_trgm on public.programmes using gin (name gin_trgm_ops);

-- The rule body is JSONB so new criteria do not need a migration:
--   qualification  ["higher_secondary", "a_levels"]                any of
--   stream_any     ["science", "commerce"]                          any of
--   subjects_all   ["Mathematics", "Physics"]                       all of
--   subjects_any   [["Physics", "Chemistry", "Computer Science"]]   one per group
--   min_marks      50                                               percentage
--   exam           {"name": "KEAM", "min_score": null, "min_rank": null}
--   notes          free text copied from the prospectus
-- Scalar columns duplicate the common criteria for filtering and for the
-- catalogue UI, and are written from the same payload as `criteria`.
create table public.eligibility_rules (
  id uuid primary key default gen_random_uuid(),
  programme_id uuid not null references public.programmes (id) on delete cascade,
  academic_year text not null,
  criteria jsonb not null,
  rule_text text not null default '',
  qualification_label text not null default '',
  required_subjects text[] not null default '{}',
  min_marks numeric(5, 2) check (min_marks is null or (min_marks >= 0 and min_marks <= 100)),
  entrance_exam text not null default '',
  source_id uuid references public.data_sources (id) on delete set null,
  verified_at timestamptz,
  effective_from date,
  effective_to date,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (programme_id, academic_year)
);
create index eligibility_rules_programme_idx on public.eligibility_rules (programme_id);

create table public.verification_events (
  id uuid primary key default gen_random_uuid(),
  entity public.verification_entity not null,
  entity_id uuid not null,
  status public.record_status not null,
  notes text not null default '',
  source_id uuid references public.data_sources (id) on delete set null,
  actor_id uuid references public.profiles (id) on delete set null,
  created_at timestamptz not null default now()
);
create index verification_events_entity_idx on public.verification_events (entity, entity_id, created_at desc);

create table public.saved_programmes (
  profile_id uuid not null references public.profiles (id) on delete cascade,
  programme_id uuid not null references public.programmes (id) on delete cascade,
  position int not null default 0,
  created_at timestamptz not null default now(),
  primary key (profile_id, programme_id)
);
create index saved_programmes_order_idx on public.saved_programmes (profile_id, position);
