-- CampusBridge 03: peer connection requests, conversations, messages, reports,
-- moderation actions and the audit trail.

create table public.connection_requests (
  id uuid primary key default gen_random_uuid(),
  sender_id uuid not null references public.profiles (id) on delete cascade,
  recipient_id uuid not null references public.profiles (id) on delete cascade,
  subject text not null check (char_length(trim(subject)) between 1 and 120),
  message text not null check (char_length(trim(message)) between 1 and 1000),
  programme text not null default '',
  status public.request_status not null default 'pending',
  created_at timestamptz not null default now(),
  responded_at timestamptz,
  expires_at timestamptz not null default now() + interval '7 days',
  check (sender_id <> recipient_id)
);
create index connection_requests_recipient_idx on public.connection_requests (recipient_id, status);
create index connection_requests_sender_idx on public.connection_requests (sender_id, status);
-- One live request per pair, in either direction.
create unique index connection_requests_live_pair
  on public.connection_requests (least(sender_id, recipient_id), greatest(sender_id, recipient_id))
  where status in ('pending', 'accepted');

create table public.conversations (
  id uuid primary key default gen_random_uuid(),
  request_id uuid not null unique references public.connection_requests (id) on delete cascade,
  created_at timestamptz not null default now(),
  last_message_at timestamptz
);
create index conversations_last_message_idx on public.conversations (last_message_at desc nulls last);

create table public.conversation_members (
  conversation_id uuid not null references public.conversations (id) on delete cascade,
  profile_id uuid not null references public.profiles (id) on delete cascade,
  last_read_at timestamptz,
  primary key (conversation_id, profile_id)
);
create index conversation_members_profile_idx on public.conversation_members (profile_id);

create table public.messages (
  id uuid primary key default gen_random_uuid(),
  conversation_id uuid not null references public.conversations (id) on delete cascade,
  sender_id uuid not null references public.profiles (id) on delete cascade,
  body text not null check (char_length(trim(body)) between 1 and 4000),
  client_id uuid,
  created_at timestamptz not null default now(),
  edited_at timestamptz,
  deleted_at timestamptz
);
create index messages_conversation_idx on public.messages (conversation_id, created_at desc);
create unique index messages_client_dedupe on public.messages (conversation_id, client_id)
  where client_id is not null;

create table public.reports (
  id uuid primary key default gen_random_uuid(),
  reporter_id uuid not null references public.profiles (id) on delete cascade,
  reported_id uuid not null references public.profiles (id) on delete cascade,
  conversation_id uuid references public.conversations (id) on delete set null,
  category text not null check (category in ('Harassment', 'Commercial spam', 'Inaccurate profile', 'Unsolicited messaging', 'Academic dishonesty', 'Impersonation', 'Inappropriate content', 'Other')),
  context text not null default '',
  details text not null check (char_length(trim(details)) between 1 and 2000),
  status public.report_status not null default 'pending',
  created_at timestamptz not null default now(),
  resolved_at timestamptz,
  resolution_notes text not null default '',
  check (reporter_id <> reported_id)
);
create index reports_status_idx on public.reports (status, created_at desc);
create index reports_reported_idx on public.reports (reported_id);

create table public.moderation_actions (
  id uuid primary key default gen_random_uuid(),
  report_id uuid not null references public.reports (id) on delete cascade,
  admin_id uuid references public.profiles (id) on delete set null,
  action public.moderation_action_kind not null,
  notes text not null default '',
  created_at timestamptz not null default now()
);
create index moderation_actions_report_idx on public.moderation_actions (report_id, created_at);

create table public.audit_log (
  id bigserial primary key,
  actor_id uuid references public.profiles (id) on delete set null,
  actor_email text not null default '',
  action text not null,
  entity text not null,
  entity_id text not null default '',
  before jsonb,
  after jsonb,
  created_at timestamptz not null default now()
);
create index audit_log_created_idx on public.audit_log (created_at desc);
create index audit_log_entity_idx on public.audit_log (entity, entity_id);
