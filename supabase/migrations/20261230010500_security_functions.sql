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
  if new.status = 'accepted' and old.status is distinct from 'accepted' then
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

  payload := jsonb_build_object(
    'type', 'message.created',
    'conversationId', new.conversation_id,
    'messageId', new.id,
    'senderId', new.sender_id,
    'body', new.body,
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

grant execute on function public.is_admin() to anon, authenticated, service_role;
grant execute on function public.my_school() to anon, authenticated, service_role;
grant execute on function public.are_blocked(uuid, uuid) to anon, authenticated, service_role;
grant execute on function public.can_view_profile(uuid) to anon, authenticated, service_role;
grant execute on function public.connection_between(uuid, uuid) to authenticated, service_role;
grant execute on function public.can_message(uuid, uuid) to authenticated, service_role;
grant execute on function public.is_conversation_member(uuid) to authenticated, service_role;
grant execute on function public.expire_stale_requests() to authenticated, service_role;
