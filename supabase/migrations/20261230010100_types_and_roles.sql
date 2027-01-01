-- CampusBridge 01: extensions, enumerations, application roles and the two
-- helpers that do not depend on any table.
--
-- Layering (each file is applied in filename order):
--   01 types/roles      02 profile tables     03 connection tables
--   04 catalogue tables 05 functions          06 row level security
--   07 triggers         08 auth bridge/audit

create extension if not exists pgcrypto;
create extension if not exists pg_trgm;

do $$
begin
  if not exists (select 1 from pg_type where typname = 'user_role' and typnamespace = 'public'::regnamespace) then
    create type public.user_role as enum ('student', 'admin');
  end if;
  if not exists (select 1 from pg_type where typname = 'account_status' and typnamespace = 'public'::regnamespace) then
    create type public.account_status as enum ('active', 'restricted', 'suspended', 'deactivated');
  end if;
  if not exists (select 1 from pg_type where typname = 'visibility_scope' and typnamespace = 'public'::regnamespace) then
    create type public.visibility_scope as enum ('all_students', 'my_university', 'hidden');
  end if;
  if not exists (select 1 from pg_type where typname = 'subject_role' and typnamespace = 'public'::regnamespace) then
    create type public.subject_role as enum ('teach', 'learn');
  end if;
  if not exists (select 1 from pg_type where typname = 'skill_level' and typnamespace = 'public'::regnamespace) then
    create type public.skill_level as enum ('beginner', 'intermediate', 'advanced');
  end if;
  if not exists (select 1 from pg_type where typname = 'request_status' and typnamespace = 'public'::regnamespace) then
    create type public.request_status as enum ('pending', 'accepted', 'declined', 'cancelled', 'expired');
  end if;
  if not exists (select 1 from pg_type where typname = 'report_status' and typnamespace = 'public'::regnamespace) then
    create type public.report_status as enum ('pending', 'in_review', 'resolved', 'dismissed');
  end if;
  if not exists (select 1 from pg_type where typname = 'record_status' and typnamespace = 'public'::regnamespace) then
    create type public.record_status as enum ('draft', 'pending_review', 'verified', 'expired');
  end if;
  if not exists (select 1 from pg_type where typname = 'institution_type' and typnamespace = 'public'::regnamespace) then
    create type public.institution_type as enum ('public_university', 'deemed_university', 'autonomous_college', 'affiliated_college', 'polytechnic');
  end if;
  if not exists (select 1 from pg_type where typname = 'programme_level' and typnamespace = 'public'::regnamespace) then
    create type public.programme_level as enum ('undergraduate', 'integrated_masters', 'postgraduate', 'diploma');
  end if;
  if not exists (select 1 from pg_type where typname = 'study_mode' and typnamespace = 'public'::regnamespace) then
    create type public.study_mode as enum ('full_time', 'part_time', 'online');
  end if;
  if not exists (select 1 from pg_type where typname = 'verification_entity' and typnamespace = 'public'::regnamespace) then
    create type public.verification_entity as enum ('institution', 'programme', 'eligibility_rule', 'source');
  end if;
  if not exists (select 1 from pg_type where typname = 'token_kind' and typnamespace = 'public'::regnamespace) then
    create type public.token_kind as enum ('verify_email', 'reset_password');
  end if;
  if not exists (select 1 from pg_type where typname = 'moderation_action_kind' and typnamespace = 'public'::regnamespace) then
    create type public.moderation_action_kind as enum ('note', 'restrict', 'unrestrict', 'resolve', 'dismiss', 'reinstate');
  end if;
end
$$;

-- Supabase already owns anon/authenticated/service_role; a local database does
-- not, so create them only when missing.
do $$
begin
  if not exists (select 1 from pg_roles where rolname = 'anon') then
    create role anon nologin noinherit;
  end if;
  if not exists (select 1 from pg_roles where rolname = 'authenticated') then
    create role authenticated nologin noinherit;
  end if;
  if not exists (select 1 from pg_roles where rolname = 'service_role') then
    create role service_role nologin noinherit bypassrls;
  end if;
end
$$;

grant usage on schema public to anon, authenticated, service_role;

create or replace function public.touch_updated_at()
returns trigger
language plpgsql
as $$
begin
  new.updated_at := now();
  return new;
end;
$$;

-- Caller identity from JWT claims. PostgREST (Supabase) and the backend both
-- set `request.jwt.claims`; the legacy `request.jwt.claim.sub` is also read so
-- the local shim and hosted Supabase behave identically.
create or replace function public.current_profile_id()
returns uuid
language sql
stable
as $$
  select coalesce(
    nullif(current_setting('request.jwt.claim.sub', true), ''),
    nullif(current_setting('request.jwt.claims', true), '')::jsonb ->> 'sub'
  )::uuid
$$;

grant execute on function public.touch_updated_at() to anon, authenticated, service_role;
grant execute on function public.current_profile_id() to anon, authenticated, service_role;
