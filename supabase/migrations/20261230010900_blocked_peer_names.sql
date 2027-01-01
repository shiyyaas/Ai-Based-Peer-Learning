-- Blocked peers are deliberately invisible to the profiles SELECT policy
-- (can_view_profile() returns false once a block exists), so a student cannot
-- read the display name of someone they blocked through ordinary RLS queries.
-- The settings screen still has to show who is blocked, so this helper returns
-- id/name pairs for the caller's own block list and nothing else.

create or replace function public.blocked_peers(target uuid default public.current_profile_id())
returns jsonb
language sql
stable
security definer
set search_path = public
as $$
  select coalesce(
    jsonb_agg(jsonb_build_object('id', b.blocked_id, 'name', p.display_name) order by b.created_at),
    '[]'::jsonb
  )
  from public.blocks b
  join public.profiles p on p.id = b.blocked_id
  where b.blocker_id = target
    and (target = public.current_profile_id() or public.is_admin())
$$;

revoke all on function public.blocked_peers(uuid) from public;
grant execute on function public.blocked_peers(uuid) to authenticated;
