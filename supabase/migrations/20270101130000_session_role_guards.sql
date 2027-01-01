-- Guard functions must see the role the request runs under, not the role that
-- owns the function. A SECURITY DEFINER function executes with current_user set
-- to its owner (postgres), so `if current_user <> 'authenticated' then return
-- new; end if` never fires and the guards below silently enforced nothing.
--
-- SET ROLE records the requested role in the `role` GUC, which survives the
-- switch into the function body, so that is what the guards read now.

create or replace function public.request_role()
returns text
language sql
stable
as $$
  select coalesce(nullif(current_setting('role', true), 'none'), '')
$$;

grant execute on function public.request_role() to anon, authenticated, service_role;

create or replace function public.guard_profile_privileges()
returns trigger
language plpgsql
security definer
set search_path = public, pg_temp
as $$
begin
  if public.request_role() <> 'authenticated' or public.is_admin() then
    return new;
  end if;
  if new.role is distinct from old.role then
    raise exception 'role cannot be changed from a student session' using errcode = '42501';
  end if;
  if new.status is distinct from old.status then
    raise exception 'account status cannot be changed from a student session' using errcode = '42501';
  end if;
  return new;
end;
$$;

create or replace function public.guard_request_transition()
returns trigger
language plpgsql
security definer
set search_path = public, pg_temp
as $$
begin
  if public.request_role() <> 'authenticated' then
    return new;
  end if;
  if new.sender_id is distinct from old.sender_id
     or new.recipient_id is distinct from old.recipient_id
     or new.subject is distinct from old.subject
     or new.message is distinct from old.message
     or new.programme is distinct from old.programme
     or new.expires_at is distinct from old.expires_at
     or new.created_at is distinct from old.created_at then
    raise exception 'a connection request is immutable except for its status' using errcode = '42501';
  end if;
  if new.status is not distinct from old.status then
    return new;
  end if;
  if not (old.status = 'pending' and new.status in ('accepted', 'declined', 'cancelled', 'expired')) then
    raise exception 'invalid request transition from % to %', old.status, new.status using errcode = '42501';
  end if;
  -- The deadline is enforced here as well as in the API, so a client talking to
  -- the database directly cannot accept an invitation that has already lapsed.
  if new.status = 'accepted' and old.expires_at <= now() then
    raise exception 'this invitation has expired' using errcode = '42501';
  end if;
  return new;
end;
$$;

create or replace function public.guard_member_identity()
returns trigger
language plpgsql
security definer
set search_path = public, pg_temp
as $$
begin
  if public.request_role() <> 'authenticated' then
    return new;
  end if;
  if new.conversation_id is distinct from old.conversation_id
     or new.profile_id is distinct from old.profile_id then
    raise exception 'conversation membership is immutable' using errcode = '42501';
  end if;
  if new.last_read_at is distinct from old.last_read_at
     and (new.last_read_at is null or new.last_read_at < old.last_read_at) then
    raise exception 'the read marker can only move forward' using errcode = '42501';
  end if;
  return new;
end;
$$;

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
  -- The API writes audit rows from administrator or privileged sessions only.
  -- A student's JWT cannot add entries, so a leaked token cannot forge an audit
  -- trail for itself or anyone else.
  if public.request_role() = 'authenticated' and not public.is_admin() then
    raise exception 'audit entries are written by administrators' using errcode = '42501';
  end if;
  select email into actor_email from public.profiles where id = p_actor;
  insert into public.audit_log (actor_id, actor_email, action, entity, entity_id, before, after)
  values (p_actor, coalesce(actor_email, ''), p_action, p_entity, p_entity_id, p_before, p_after);
end;
$$;

grant execute on function public.record_audit(uuid, text, text, text, jsonb, jsonb)
  to authenticated, service_role;
