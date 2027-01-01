-- CampusBridge 07: attach triggers to tables. Kept separate from the tables so
-- the dependency order stays obvious: tables, functions, policies, triggers.

create trigger profiles_touch before update on public.profiles
  for each row execute function public.touch_updated_at();
create trigger student_academic_touch before update on public.student_academic
  for each row execute function public.touch_updated_at();
create trigger institutions_touch before update on public.institutions
  for each row execute function public.touch_updated_at();
create trigger programmes_touch before update on public.programmes
  for each row execute function public.touch_updated_at();
create trigger eligibility_rules_touch before update on public.eligibility_rules
  for each row execute function public.touch_updated_at();

create trigger connection_requests_accepted
  before update of status on public.connection_requests
  for each row execute function public.on_request_accepted();

create trigger messages_notify after insert on public.messages
  for each row execute function public.on_message_created();
