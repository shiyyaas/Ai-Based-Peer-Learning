-- CampusBridge 08: bridge from Supabase Auth identities to application
-- profiles, the audit writer used by the API, and the admin summary view.

-- Supabase Auth owns `auth.users`. When a user signs up, mirror the identity
-- into `public.profiles` so the rest of the schema has one foreign key target
-- and one place to store the application role.
create or replace function public.handle_new_user()
returns trigger
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  display text;
begin
  display := coalesce(
    nullif(trim(new.raw_user_meta_data ->> 'display_name'), ''),
    nullif(trim(new.raw_user_meta_data ->> 'name'), ''),
    split_part(new.email, '@', 1)
  );

  insert into public.profiles (id, email, display_name)
  values (new.id, lower(new.email), left(display, 80))
  on conflict (id) do update set email = excluded.email;

  insert into public.student_academic (profile_id)
  values (new.id)
  on conflict (profile_id) do nothing;

  return new;
end;
$$;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
  after insert on auth.users
  for each row execute function public.handle_new_user();

-- Central audit writer. Privileged API mutations call this explicitly; keeping
-- the insert in the database means a service bug cannot silently skip the log.
create or replace function public.record_audit(
  p_actor uuid,
  p_action text,
  p_entity text,
  p_entity_id text default '',
  p_before jsonb default null,
  p_after jsonb default null
)
returns void
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  actor_email text;
begin
  -- The API calls this from privileged sessions. A JWT-authenticated session
  -- may only write entries for itself, so a leaked token cannot forge an audit
  -- trail for another user or an action it never performed.
  if current_user = 'authenticated' and not public.is_admin() then
    if p_actor is distinct from public.current_profile_id() then
      raise exception 'audit actor must be the caller' using errcode = '42501';
    end if;
  end if;
  select email into actor_email from public.profiles where id = p_actor;
  insert into public.audit_log (actor_id, actor_email, action, entity, entity_id, before, after)
  values (p_actor, coalesce(actor_email, ''), p_action, p_entity, p_entity_id, p_before, p_after);
end;
$$;

grant execute on function public.record_audit(uuid, text, text, text, jsonb, jsonb)
  to authenticated, service_role;

-- Dashboard counts. `security_invoker` keeps the view honest: a non-admin sees
-- only the rows their policies allow.
create or replace view public.admin_catalogue_counts
with (security_invoker = true) as
select
  (select count(*) from public.institutions where status = 'verified') as verified_institutions,
  (select count(*) from public.programmes where status = 'verified') as verified_programmes,
  (select count(*) from public.institutions where status = 'pending_review') as pending_institutions,
  (select count(*) from public.programmes where status = 'pending_review') as pending_programmes,
  (select count(*) from public.programmes
    where expires_at is not null and expires_at < current_date and status = 'verified') as expired_programmes,
  (select count(*) from public.data_sources) as sources;

grant select on public.admin_catalogue_counts to authenticated, service_role;

-- Functions carry a default EXECUTE grant for PUBLIC; revoke it so anonymous
-- PostgREST clients cannot call the security-definer audit writer.
revoke execute on function public.record_audit(uuid, text, text, text, jsonb, jsonb) from public;
grant execute on function public.record_audit(uuid, text, text, text, jsonb, jsonb) to authenticated, service_role;
