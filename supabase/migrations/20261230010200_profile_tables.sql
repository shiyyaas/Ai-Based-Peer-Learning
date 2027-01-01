-- CampusBridge 02: student profiles, academic background, learning preferences,
-- blocks, and authentication-support tables.

-- The link to auth.users is enforced by the application rather than a foreign
-- key: deleting the auth user must not erase the profile, because the profile
-- is anonymised and kept as the reference for moderation history and for
-- messages the student already sent.
create table public.profiles (
  id uuid primary key,
  email text not null,
  display_name text not null check (char_length(trim(display_name)) between 1 and 80),
  role public.user_role not null default 'student',
  status public.account_status not null default 'active',
  school text not null default '',
  course text not null default '',
  year_of_study text not null default '',
  bio text not null default '',
  avatar text,
  language text not null default 'English',
  preferred_slot text not null default '',
  preferred_format text not null default '',
  visibility public.visibility_scope not null default 'all_students',
  onboarding_complete boolean not null default false,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  deleted_at timestamptz,
  last_seen_at timestamptz
);
create unique index profiles_email_key on public.profiles (lower(email));
create index profiles_discovery_idx on public.profiles (visibility, school) where deleted_at is null;
create index profiles_role_idx on public.profiles (role) where role = 'admin';

create table public.student_academic (
  profile_id uuid primary key references public.profiles (id) on delete cascade,
  qualification text not null default '',
  stream text not null default '',
  marks numeric(5, 2) check (marks is null or (marks >= 0 and marks <= 100)),
  subjects text not null default '',
  exam text not null default '',
  level text not null default '',
  course_interest text not null default '',
  district text not null default '',
  budget numeric(10, 2) check (budget is null or budget >= 0),
  institution_type text not null default '',
  updated_at timestamptz not null default now()
);

create table public.subjects (
  id serial primary key,
  name text not null unique,
  category text not null,
  scope text not null default 'school' check (scope in ('school', 'higher_ed', 'both')),
  created_at timestamptz not null default now()
);

create table public.languages (
  code text primary key,
  name text not null unique
);

create table public.availability_slots (
  id serial primary key,
  label text not null unique,
  sort_order int not null default 0
);

create table public.profile_subjects (
  id uuid primary key default gen_random_uuid(),
  profile_id uuid not null references public.profiles (id) on delete cascade,
  subject_id int not null references public.subjects (id) on delete restrict,
  role public.subject_role not null,
  level public.skill_level not null default 'intermediate',
  note text not null default '',
  created_at timestamptz not null default now(),
  unique (profile_id, subject_id, role)
);
create index profile_subjects_subject_idx on public.profile_subjects (subject_id, role);
create index profile_subjects_profile_idx on public.profile_subjects (profile_id);

create table public.profile_skills (
  id uuid primary key default gen_random_uuid(),
  profile_id uuid not null references public.profiles (id) on delete cascade,
  name text not null check (char_length(trim(name)) between 1 and 60),
  level public.skill_level not null default 'intermediate',
  created_at timestamptz not null default now()
);
create unique index profile_skills_unique on public.profile_skills (profile_id, lower(name));

create table public.learning_goals (
  id uuid primary key default gen_random_uuid(),
  profile_id uuid not null references public.profiles (id) on delete cascade,
  goal text not null check (char_length(trim(goal)) between 1 and 200),
  target_date date,
  achieved_at timestamptz,
  created_at timestamptz not null default now()
);
create index learning_goals_profile_idx on public.learning_goals (profile_id);

create table public.profile_availability (
  profile_id uuid not null references public.profiles (id) on delete cascade,
  slot_id int not null references public.availability_slots (id) on delete cascade,
  primary key (profile_id, slot_id)
);

create table public.blocks (
  blocker_id uuid not null references public.profiles (id) on delete cascade,
  blocked_id uuid not null references public.profiles (id) on delete cascade,
  created_at timestamptz not null default now(),
  primary key (blocker_id, blocked_id),
  check (blocker_id <> blocked_id)
);
create index blocks_blocked_idx on public.blocks (blocked_id);

-- One-time tokens (email verification, password reset). Only a hash is stored.
create table public.auth_tokens (
  id uuid primary key default gen_random_uuid(),
  profile_id uuid not null references public.profiles (id) on delete cascade,
  kind public.token_kind not null,
  token_hash text not null unique,
  expires_at timestamptz not null,
  used_at timestamptz,
  created_at timestamptz not null default now()
);
create index auth_tokens_profile_idx on public.auth_tokens (profile_id, kind);

create table public.refresh_tokens (
  id uuid primary key default gen_random_uuid(),
  profile_id uuid not null references public.profiles (id) on delete cascade,
  token_hash text not null unique,
  user_agent text not null default '',
  expires_at timestamptz not null,
  revoked_at timestamptz,
  created_at timestamptz not null default now()
);
create index refresh_tokens_profile_idx on public.refresh_tokens (profile_id);

-- Development mailer sink. Production uses Supabase Auth email delivery; the
-- local backend writes here and exposes /api/v1/dev/outbox when DEV_MODE=true.
-- Outgoing mail. Rows are written in the same transaction as the action that
-- caused them, so a mail can never be lost with a rolled-back request; delivery
-- marks the row and a retry job picks up anything still unsent.
create table public.email_outbox (
  id uuid primary key default gen_random_uuid(),
  recipient text not null,
  subject text not null,
  body text not null,
  created_at timestamptz not null default now(),
  sent_at timestamptz,
  attempts int not null default 0,
  last_error text
);
