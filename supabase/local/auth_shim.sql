-- Local development only: a minimal stand-in for the Supabase `auth` schema.
--
-- NEVER apply this file to a hosted Supabase project. Supabase already owns
-- `auth.users`, `auth.uid()` and the JWT settings; this shim recreates just the
-- parts the migrations and the RLS test-suite depend on so the whole schema can
-- be exercised on a plain PostgreSQL server.
--
-- `npm run db:local` (see backend/scripts/dev_db.py) applies it before the
-- migrations when the connection string points at a local database.

create schema if not exists auth;

-- Roles are created before any grant so this shim can run before the
-- migrations on a bare PostgreSQL server.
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


create table if not exists auth.users (
  id uuid primary key default gen_random_uuid(),
  email text not null unique,
  encrypted_password text,
  email_confirmed_at timestamptz,
  last_sign_in_at timestamptz,
  raw_user_meta_data jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

-- Supabase reads the caller identity from the JWT claims that PostgREST places
-- in the session settings. Both the legacy single-claim setting and the modern
-- JSON claims setting are supported so the shim behaves like the real thing.
create or replace function auth.uid()
returns uuid
language sql
stable
as $$
  select coalesce(
    nullif(current_setting('request.jwt.claim.sub', true), ''),
    nullif(current_setting('request.jwt.claims', true), '')::jsonb ->> 'sub'
  )::uuid
$$;

create or replace function auth.role()
returns text
language sql
stable
as $$
  select coalesce(
    nullif(current_setting('request.jwt.claim.role', true), ''),
    nullif(current_setting('request.jwt.claims', true), '')::jsonb ->> 'role',
    'anon'
  )
$$;

create or replace function auth.jwt()
returns jsonb
language sql
stable
as $$
  select coalesce(nullif(current_setting('request.jwt.claims', true), '')::jsonb, '{}'::jsonb)
$$;

grant usage on schema auth to anon, authenticated, service_role;
grant select on auth.users to service_role;
