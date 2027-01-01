-- CampusBridge 06: Row Level Security. Every table is enabled; a table without
-- a policy denies everything, which is the intended fail-closed default.
--
-- The API connects with a privileged role, but these policies are the second
-- line of defence: a leaked token used directly against PostgREST cannot read
-- another student's data, messages, or the draft catalogue.

alter table public.profiles enable row level security;
alter table public.student_academic enable row level security;
alter table public.profile_subjects enable row level security;
alter table public.profile_skills enable row level security;
alter table public.learning_goals enable row level security;
alter table public.profile_availability enable row level security;
alter table public.blocks enable row level security;
alter table public.auth_tokens enable row level security;
alter table public.refresh_tokens enable row level security;
alter table public.email_outbox enable row level security;
alter table public.subjects enable row level security;
alter table public.languages enable row level security;
alter table public.availability_slots enable row level security;
alter table public.connection_requests enable row level security;
alter table public.conversations enable row level security;
alter table public.conversation_members enable row level security;
alter table public.messages enable row level security;
alter table public.reports enable row level security;
alter table public.moderation_actions enable row level security;
alter table public.audit_log enable row level security;
alter table public.data_sources enable row level security;
alter table public.institutions enable row level security;
alter table public.programmes enable row level security;
alter table public.eligibility_rules enable row level security;
alter table public.verification_events enable row level security;
alter table public.saved_programmes enable row level security;

-- Reference data -----------------------------------------------------------------
create policy subjects_read on public.subjects for select to anon, authenticated using (true);
create policy subjects_admin_write on public.subjects for all to authenticated
  using (public.is_admin()) with check (public.is_admin());
create policy languages_read on public.languages for select to anon, authenticated using (true);
create policy languages_admin_write on public.languages for all to authenticated
  using (public.is_admin()) with check (public.is_admin());
create policy slots_read on public.availability_slots for select to anon, authenticated using (true);
create policy slots_admin_write on public.availability_slots for all to authenticated
  using (public.is_admin()) with check (public.is_admin());

-- Profiles -----------------------------------------------------------------------
create policy profiles_select on public.profiles for select to authenticated
  using (public.can_view_profile(id));
-- Students may edit their own row, but `role` and `status` are guarded by
-- public.guard_profile_privileges() (migration 07) so an UPDATE cannot promote
-- the caller to admin or lift their own restriction.
create policy profiles_update_own on public.profiles for update to authenticated
  using (id = public.current_profile_id())
  with check (id = public.current_profile_id());
create policy profiles_admin_all on public.profiles for all to authenticated
  using (public.is_admin()) with check (public.is_admin());

create policy academic_select on public.student_academic for select to authenticated
  using (profile_id = public.current_profile_id() or public.is_admin());
create policy academic_write on public.student_academic for all to authenticated
  using (profile_id = public.current_profile_id())
  with check (profile_id = public.current_profile_id());

create policy profile_subjects_select on public.profile_subjects for select to authenticated
  using (public.can_view_profile(profile_id) or public.is_admin());
create policy profile_subjects_write on public.profile_subjects for all to authenticated
  using (profile_id = public.current_profile_id())
  with check (profile_id = public.current_profile_id());

create policy profile_skills_select on public.profile_skills for select to authenticated
  using (public.can_view_profile(profile_id) or public.is_admin());
create policy profile_skills_write on public.profile_skills for all to authenticated
  using (profile_id = public.current_profile_id())
  with check (profile_id = public.current_profile_id());

create policy learning_goals_select on public.learning_goals for select to authenticated
  using (profile_id = public.current_profile_id() or public.is_admin());
create policy learning_goals_write on public.learning_goals for all to authenticated
  using (profile_id = public.current_profile_id())
  with check (profile_id = public.current_profile_id());

create policy availability_select on public.profile_availability for select to authenticated
  using (public.can_view_profile(profile_id) or public.is_admin());
create policy availability_write on public.profile_availability for all to authenticated
  using (profile_id = public.current_profile_id())
  with check (profile_id = public.current_profile_id());

-- Blocks are private to the blocker; the blocked student is never told.
create policy blocks_select on public.blocks for select to authenticated
  using (blocker_id = public.current_profile_id() or public.is_admin());
create policy blocks_write on public.blocks for all to authenticated
  using (blocker_id = public.current_profile_id())
  with check (blocker_id = public.current_profile_id());

-- Auth tables are never exposed to API clients. The backend uses the service
-- role; the deny policy makes a misconfigured client fail closed.
create policy auth_tokens_none on public.auth_tokens for select to authenticated using (false);
create policy refresh_tokens_none on public.refresh_tokens for select to authenticated using (false);
create policy email_outbox_none on public.email_outbox for select to authenticated using (false);

-- Connections and messages -------------------------------------------------------
create policy requests_select on public.connection_requests for select to authenticated
  using (sender_id = public.current_profile_id() or recipient_id = public.current_profile_id() or public.is_admin());

create policy requests_insert on public.connection_requests for insert to authenticated
  with check (
    sender_id = public.current_profile_id()
    and public.can_view_profile(recipient_id)
    and not public.are_blocked(sender_id, recipient_id)
    and exists (select 1 from public.profiles p where p.id = sender_id and p.status = 'active')
  );

-- The recipient may accept or decline; the sender may cancel. Any other
-- transition is rejected by the WITH CHECK clause and again by
-- public.guard_request_transition(), which also freezes both participant IDs
-- so an accepted request cannot be redirected at another student.
create policy requests_update on public.connection_requests for update to authenticated
  using (sender_id = public.current_profile_id() or recipient_id = public.current_profile_id() or public.is_admin())
  with check (
    public.is_admin()
    or (recipient_id = public.current_profile_id() and status in ('accepted', 'declined', 'expired'))
    or (sender_id = public.current_profile_id() and status in ('cancelled', 'expired'))
  );

create policy conversations_select on public.conversations for select to authenticated
  using (public.is_conversation_member(id) or public.is_admin());
create policy members_select on public.conversation_members for select to authenticated
  using (profile_id = public.current_profile_id() or public.is_conversation_member(conversation_id) or public.is_admin());
create policy members_update_own on public.conversation_members for update to authenticated
  using (profile_id = public.current_profile_id())
  with check (profile_id = public.current_profile_id());

create policy messages_select on public.messages for select to authenticated
  using (public.is_conversation_member(conversation_id) or public.is_admin());
create policy messages_insert on public.messages for insert to authenticated
  with check (
    sender_id = public.current_profile_id()
    and deleted_at is null
    and public.is_conversation_member(conversation_id)
    and exists (
      select 1
      from public.conversations c
      join public.conversation_members other
        on other.conversation_id = c.id and other.profile_id <> public.current_profile_id()
      where c.id = messages.conversation_id
        and public.can_message(public.current_profile_id(), other.profile_id)
    )
  );

-- Moderation ---------------------------------------------------------------------
create policy reports_select on public.reports for select to authenticated
  using (reporter_id = public.current_profile_id() or public.is_admin());
create policy reports_insert on public.reports for insert to authenticated
  with check (reporter_id = public.current_profile_id() and public.can_view_profile(reported_id));
create policy reports_admin_update on public.reports for update to authenticated
  using (public.is_admin()) with check (public.is_admin());

create policy moderation_select on public.moderation_actions for select to authenticated
  using (public.is_admin());
create policy moderation_insert on public.moderation_actions for insert to authenticated
  with check (public.is_admin());

create policy audit_select on public.audit_log for select to authenticated
  using (public.is_admin());
create policy audit_insert on public.audit_log for insert to authenticated
  with check (public.is_admin());

-- Catalogue ----------------------------------------------------------------------
create policy institutions_read on public.institutions for select to anon, authenticated
  using (
    (status = 'verified' and archived_at is null and (expires_at is null or expires_at >= current_date))
    or public.is_admin()
  );
create policy institutions_admin_write on public.institutions for all to authenticated
  using (public.is_admin()) with check (public.is_admin());

create policy programmes_read on public.programmes for select to anon, authenticated
  using (
    (
      status = 'verified'
      and archived_at is null
      and (expires_at is null or expires_at >= current_date)
      and exists (
        select 1 from public.institutions i
        where i.id = programmes.institution_id
          and i.status = 'verified'
          and i.archived_at is null
          and (i.expires_at is null or i.expires_at >= current_date)
      )
    )
    or public.is_admin()
  );
create policy programmes_admin_write on public.programmes for all to authenticated
  using (public.is_admin()) with check (public.is_admin());

create policy rules_read on public.eligibility_rules for select to anon, authenticated
  using (
    exists (
      select 1 from public.programmes p
      where p.id = eligibility_rules.programme_id
        and p.status = 'verified'
        and p.archived_at is null
        and (p.expires_at is null or p.expires_at >= current_date)
    )
    or public.is_admin()
  );
create policy rules_admin_write on public.eligibility_rules for all to authenticated
  using (public.is_admin()) with check (public.is_admin());

create policy sources_read on public.data_sources for select to authenticated using (true);
create policy sources_admin_write on public.data_sources for all to authenticated
  using (public.is_admin()) with check (public.is_admin());

create policy verification_read on public.verification_events for select to authenticated
  using (public.is_admin());
create policy verification_write on public.verification_events for insert to authenticated
  with check (public.is_admin());

create policy saved_select on public.saved_programmes for select to authenticated
  using (profile_id = public.current_profile_id());
create policy saved_write on public.saved_programmes for all to authenticated
  using (profile_id = public.current_profile_id())
  with check (profile_id = public.current_profile_id());

-- Grants -------------------------------------------------------------------------
grant select on public.subjects, public.languages, public.availability_slots,
  public.institutions, public.programmes, public.eligibility_rules to anon;
grant select on public.subjects, public.languages, public.availability_slots to authenticated;
grant select, insert, update, delete on public.student_academic,
  public.profile_subjects, public.profile_skills, public.learning_goals,
  public.profile_availability, public.blocks, public.connection_requests,
  public.conversations, public.conversation_members, public.messages, public.reports,
  public.moderation_actions, public.institutions, public.programmes,
  public.eligibility_rules, public.data_sources, public.verification_events,
  public.saved_programmes to authenticated;
-- Profiles carry an email address, and RLS filters rows but never columns.
-- Authenticated clients therefore get an explicit column list that omits
-- `email`; the API reads it through public.own_email() / public.admin_email().
revoke all on public.profiles from authenticated;
grant select (id, display_name, role, status, school, course, year_of_study, bio,
  avatar, language, preferred_slot, preferred_format, visibility,
  onboarding_complete, created_at, updated_at, deleted_at, last_seen_at)
  on public.profiles to authenticated;
grant update (display_name, school, course, year_of_study, bio, avatar, language,
  preferred_slot, preferred_format, visibility, onboarding_complete, role, status)
  on public.profiles to authenticated;

-- A conversation member may only advance their read marker.
revoke update on public.conversation_members from authenticated;
grant update (last_read_at) on public.conversation_members to authenticated;

grant select on public.data_sources to authenticated;
grant select, insert on public.audit_log to authenticated;
grant usage on sequence public.audit_log_id_seq to authenticated;

grant usage on sequence public.subjects_id_seq, public.availability_slots_id_seq,
  public.audit_log_id_seq to authenticated;

grant all on all tables in schema public to service_role;
grant all on all sequences in schema public to service_role;
