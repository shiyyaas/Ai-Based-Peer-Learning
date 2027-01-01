-- CampusBridge 05: security-definer helpers used by RLS, lifecycle functions
-- and the triggers that connect requests, conversations and messages.
--
-- Every function pins `search_path = public, pg_temp` and is owned by the
-- migration role, so it runs with the privileges needed to answer a policy
-- question without exposing the underlying rows.

create or replace function public.is_admin()
returns boolean
language sql
stable
security definer
set search_path = public, pg_temp
as $$
  select exists (
    select 1 from public.profiles p
    where p.id = public.current_profile_id()
      and p.role = 'admin'
      and p.status <> 'deactivated'
  )
$$;

create or replace function public.my_school()
returns text
language sql
stable
security definer
set search_path = public, pg_temp
as $$
  select nullif(trim(p.school), '') from public.profiles p where p.id = public.current_profile_id()
$$;

create or replace function public.are_blocked(a uuid, b uuid)
returns boolean
language sql
stable
security definer
set search_path = public, pg_temp
as $$
  select exists (
    select 1 from public.blocks bl
    where (bl.blocker_id = a and bl.blocked_id = b)
       or (bl.blocker_id = b and bl.blocked_id = a)
  )
$$;

-- A profile is discoverable when it is active, onboarded, not hidden, and is
-- either open to every student or limited to the same institution. Blocks and
-- restricted accounts always win.
create or replace function public.can_view_profile(target uuid)
returns boolean
language sql
stable
security definer
set search_path = public, pg_temp
as $$
  select exists (
    select 1
    from public.profiles p
    where p.id = target
      and p.deleted_at is null
      and p.status = 'active'
      and (
        target = public.current_profile_id()
        or public.is_admin()
        or (
          p.onboarding_complete
          and p.visibility <> 'hidden'
          and (p.visibility = 'all_students' or lower(p.school) = lower(coalesce(public.my_school(), '')))
          and not public.are_blocked(public.current_profile_id(), target)
        )
      )
  )
$$;

-- Email lives on the profile row but must not be readable by other students.
-- Column privileges are revoked in migration 06; these helpers are the only
-- way an API session can read it, and each one decides who may.
create or replace function public.own_email()
returns text
language sql
stable
security definer
set search_path = public, pg_temp
as $$
  select p.email from public.profiles p where p.id = public.current_profile_id()
$$;

create or replace function public.admin_email(target uuid)
returns text
language sql
stable
security definer
set search_path = public, pg_temp
as $$
  select case when public.is_admin() then p.email else null end
  from public.profiles p where p.id = target
$$;

-- The admin user directory. It exists as a function because `profiles.email`
-- is not readable through the table; the body returns no rows to a caller who
-- is not an administrator.
create or replace function public.admin_user_directory(p_query text default '', p_limit int default 100)
returns table (
  id uuid, display_name text, email text, role public.user_role,
  status public.account_status, school text, course text,
  visibility public.visibility_scope, created_at timestamptz,
  last_seen_at timestamptz, reports_against bigint
)
language sql
stable
security definer
set search_path = public, pg_temp
as $$
  select p.id, p.display_name, p.email, p.role, p.status, p.school, p.course,
         p.visibility, p.created_at, p.last_seen_at,
         (select count(*) from public.reports r where r.reported_id = p.id)
  from public.profiles p
  where public.is_admin()
    and p.deleted_at is null
    and (
      coalesce(p_query, '') = ''
      or p.display_name ilike '%' || p_query || '%'
      or p.email ilike '%' || p_query || '%'
    )
  order by p.created_at desc
  limit greatest(1, least(coalesce(p_limit, 100), 500))
$$;

-- A participant may always see the identity card of the student they are
-- connected to, even after that student hides their profile from discovery or
-- their account is restricted. Without this the request list and every
-- conversation would disappear the moment a peer changed their visibility.
create or replace function public.peer_card(target uuid)
returns table (display_name text, avatar text, school text, course text)
language sql
stable
security definer
set search_path = public, pg_temp
as $$
  select p.display_name, p.avatar, p.school, p.course
  from public.profiles p
  where p.id = target
    and (
      target = public.current_profile_id()
      or public.is_admin()
      or exists (
        select 1 from public.connection_requests c
        where (c.sender_id = public.current_profile_id() and c.recipient_id = target)
           or (c.recipient_id = public.current_profile_id() and c.sender_id = target)
      )
      or exists (
        select 1
        from public.conversation_members mine
        join public.conversation_members theirs
          on theirs.conversation_id = mine.conversation_id
        where mine.profile_id = public.current_profile_id()
          and theirs.profile_id = target
      )
    )
$$;

create or replace function public.connection_between(a uuid, b uuid)
returns uuid
language sql
stable
security definer
set search_path = public, pg_temp
as $$
  select c.id
  from public.connection_requests c
  where c.status = 'accepted'
    and ((c.sender_id = a and c.recipient_id = b) or (c.sender_id = b and c.recipient_id = a))
  limit 1
$$;

-- Messaging requires an accepted connection, two active accounts and no block
-- in either direction.
create or replace function public.can_message(a uuid, b uuid)
returns boolean
language sql
stable
security definer
set search_path = public, pg_temp
as $$
  select public.connection_between(a, b) is not null
     and not public.are_blocked(a, b)
     and exists (select 1 from public.profiles p where p.id = a and p.status = 'active' and p.deleted_at is null)
     and exists (select 1 from public.profiles p where p.id = b and p.status = 'active' and p.deleted_at is null)
$$;

create or replace function public.is_conversation_member(conv uuid)
returns boolean
language sql
stable
security definer
set search_path = public, pg_temp
as $$
  select exists (
    select 1 from public.conversation_members m
    where m.conversation_id = conv and m.profile_id = public.current_profile_id()
  )
$$;

-- Guard: a student may edit their own profile but never their own role or
-- account status. Privileged (service) sessions are exempt, and admins may
-- change both through the moderation endpoints.
create or replace function public.guard_profile_privileges()
returns trigger
language plpgsql
security definer
set search_path = public, pg_temp
as $$
begin
  if current_user <> 'authenticated' or public.is_admin() then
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

-- Guard: request participants and the request itself are immutable. Only the
-- status may move, and only along pending -> {accepted, declined, cancelled,
-- expired}. Without this a participant could rewrite sender_id/recipient_id
-- and have the acceptance trigger open a conversation with someone else.
create or replace function public.guard_request_transition()
returns trigger
language plpgsql
security definer
set search_path = public, pg_temp
as $$
begin
  if current_user <> 'authenticated' then
    return new;
  end if;
  if new.sender_id is distinct from old.sender_id
     or new.recipient_id is distinct from old.recipient_id
     or new.subject is distinct from old.subject
     or new.message is distinct from old.message
     or new.created_at is distinct from old.created_at then
    raise exception 'a connection request is immutable except for its status' using errcode = '42501';
  end if;
  if new.status is not distinct from old.status then
    return new;
  end if;
  if not (old.status = 'pending' and new.status in ('accepted', 'declined', 'cancelled', 'expired')) then
    raise exception 'invalid request transition from % to %', old.status, new.status using errcode = '42501';
  end if;
  return new;
end;
$$;

-- Guard: a conversation member may only advance their read marker.
create or replace function public.guard_member_identity()
returns trigger
language plpgsql
security definer
set search_path = public, pg_temp
as $$
begin
  if current_user <> 'authenticated' then
    return new;
  end if;
  if new.conversation_id is distinct from old.conversation_id
     or new.profile_id is distinct from old.profile_id then
    raise exception 'conversation membership is immutable' using errcode = '42501';
  end if;
  return new;
end;
$$;

-- Pending invitations age out after seven days. Called by a scheduled job in
-- production and lazily by the API when a student opens their request list.
create or replace function public.expire_stale_requests()
returns int
language sql
security definer
set search_path = public, pg_temp
as $$
  with updated as (
    update public.connection_requests
       set status = 'expired'
     where status = 'pending' and expires_at < now()
     returning 1
  )
  select count(*)::int from updated
$$;

-- Accepting a request opens exactly one conversation with both students.
create or replace function public.on_request_accepted()
returns trigger
language plpgsql
security definer
set search_path = public, pg_temp
as $$
begin
  if new.status = 'accepted' and old.status = 'pending' then
    insert into public.conversations (request_id)
    values (new.id)
    on conflict (request_id) do nothing;

    insert into public.conversation_members (conversation_id, profile_id)
    select c.id, new.sender_id from public.conversations c where c.request_id = new.id
    on conflict do nothing;
    insert into public.conversation_members (conversation_id, profile_id)
    select c.id, new.recipient_id from public.conversations c where c.request_id = new.id
    on conflict do nothing;
  end if;
  if new.status <> 'pending' and old.status = 'pending' then
    new.responded_at := now();
  end if;
  return new;
end;
$$;

-- Fan-out to the backend websocket gateway. pg_notify works on any Postgres,
-- including Supabase, so realtime needs no second SDK in the browser.
create or replace function public.on_message_created()
returns trigger
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  payload jsonb;
begin
  update public.conversations
     set last_message_at = new.created_at
   where id = new.conversation_id;

  -- Only identifiers travel through pg_notify: a 4000-character body can push
  -- the payload past the 8000-byte NOTIFY limit and abort the insert. Clients
  -- refetch the message through the API.
  payload := jsonb_build_object(
    'type', 'message.created',
    'conversationId', new.conversation_id,
    'messageId', new.id,
    'senderId', new.sender_id,
    'createdAt', new.created_at,
    'members', (
      select coalesce(jsonb_agg(m.profile_id), '[]'::jsonb)
      from public.conversation_members m
      where m.conversation_id = new.conversation_id
    )
  );

  perform pg_notify('campusbridge_events', payload::text);
  return new;
end;
$$;

-- Functions are executable by PUBLIC by default, which would let an anonymous
-- PostgREST client call the security-definer helpers. Revoke first, then grant
-- to the roles that need them.
revoke execute on function public.is_admin() from public;
revoke execute on function public.my_school() from public;
revoke execute on function public.are_blocked(uuid, uuid) from public;
revoke execute on function public.can_view_profile(uuid) from public;
revoke execute on function public.connection_between(uuid, uuid) from public;
revoke execute on function public.can_message(uuid, uuid) from public;
revoke execute on function public.is_conversation_member(uuid) from public;
revoke execute on function public.expire_stale_requests() from public;
revoke execute on function public.own_email() from public;
revoke execute on function public.admin_email(uuid) from public;
revoke execute on function public.admin_user_directory(text, int) from public;
revoke execute on function public.peer_card(uuid) from public;

grant execute on function public.is_admin() to anon, authenticated, service_role;
grant execute on function public.my_school() to anon, authenticated, service_role;
grant execute on function public.are_blocked(uuid, uuid) to anon, authenticated, service_role;
grant execute on function public.can_view_profile(uuid) to anon, authenticated, service_role;
grant execute on function public.connection_between(uuid, uuid) to authenticated, service_role;
grant execute on function public.can_message(uuid, uuid) to authenticated, service_role;
grant execute on function public.is_conversation_member(uuid) to authenticated, service_role;
grant execute on function public.expire_stale_requests() to authenticated, service_role;
grant execute on function public.own_email() to authenticated, service_role;
grant execute on function public.admin_email(uuid) to authenticated, service_role;
grant execute on function public.admin_user_directory(text, int) to authenticated, service_role;
grant execute on function public.peer_card(uuid) to authenticated, service_role;
