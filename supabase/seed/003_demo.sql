-- Demo workspace: one administrator, one demo student and six peers.
--
-- These are synthetic accounts. The password for every account is DemoPass1
-- (a bcrypt hash of it is stored below; see README for why a fixture password
-- exists at all). Emails use the reserved .test domain on purpose so that no
-- real address can receive mail.
--
-- Idempotent: re-running updates the same rows instead of duplicating them.

begin;

-- Passwords: bcrypt('DemoPass1', cost 12)
do $$
declare
  demo_hash text := '$2b$12$jMVHjawJOOisZZ6SU.1ZJuGIqrrnWIyBox0JdL1hJWj7Ke7XDempm';
  admin_id uuid := '11111111-1111-4111-8111-111111111111';
  me uuid := '22222222-2222-4222-8222-222222222222';
  priya uuid := '33333333-3333-4333-8333-333333333333';
  rohan uuid := '44444444-4444-4444-8444-444444444444';
  aisha uuid := '55555555-5555-4555-8555-555555555555';
  devi uuid := '66666666-6666-4666-8666-666666666666';
  joseph uuid := '77777777-7777-4777-8777-777777777777';
  nadia uuid := '88888888-8888-4888-8888-888888888888';
  request_id uuid;
  conv uuid;
begin
  insert into auth.users (id, email, encrypted_password, email_confirmed_at, raw_user_meta_data)
  values
    (admin_id, 'admin@example.test', demo_hash, now(), '{"display_name": "CampusBridge Admin"}'),
    (me, 'student@example.test', demo_hash, now(), '{"display_name": "Ananya Menon"}'),
    (priya, 'priya@example.test', demo_hash, now(), '{"display_name": "Priya Nair"}'),
    (rohan, 'rohan@example.test', demo_hash, now(), '{"display_name": "Rohan Das"}'),
    (aisha, 'aisha@example.test', demo_hash, now(), '{"display_name": "Aisha Rahman"}'),
    (devi, 'devi@example.test', demo_hash, now(), '{"display_name": "Devika Pillai"}'),
    (joseph, 'joseph@example.test', demo_hash, now(), '{"display_name": "Joseph Kurian"}'),
    (nadia, 'nadia@example.test', demo_hash, now(), '{"display_name": "Nadia Fathima"}')
  on conflict (id) do update
    set email = excluded.email, encrypted_password = excluded.encrypted_password,
        email_confirmed_at = excluded.email_confirmed_at,
        raw_user_meta_data = excluded.raw_user_meta_data;

  update public.profiles set
    role = 'admin', status = 'active', school = 'CampusBridge', course = 'Operations',
    year_of_study = '', bio = 'Maintains the verified catalogue and reviews safety reports.',
    visibility = 'hidden', onboarding_complete = true, language = 'English',
    preferred_slot = 'Weekday evenings', preferred_format = 'Online only'
  where id = admin_id;

  update public.profiles set
    school = 'St. Berchmans College', course = 'BCA', year_of_study = 'Year 2',
    bio = 'Second-year BCA student. Strong in Python and databases, working on data structures and linear algebra this semester.',
    language = 'English', preferred_slot = 'Weekday evenings',
    preferred_format = 'Online or campus library', visibility = 'all_students',
    onboarding_complete = true
  where id = me;

  update public.profiles set
    school = 'St. Berchmans College', course = 'B.Sc. Computer Science', year_of_study = 'Year 3',
    bio = 'Final-year computer science student. Teaches data structures and algorithms; wants help with machine learning maths.',
    language = 'English', preferred_slot = 'Weekday evenings',
    preferred_format = 'Online or campus library', visibility = 'all_students',
    onboarding_complete = true
  where id = priya;

  update public.profiles set
    school = 'Sacred Heart College, Thevara', course = 'B.Com.', year_of_study = 'Year 2',
    bio = 'Commerce student comfortable with financial accounting and business studies. Learning Python for data work.',
    language = 'Malayalam', preferred_slot = 'Weekend afternoons',
    preferred_format = 'Online only', visibility = 'all_students',
    onboarding_complete = true
  where id = rohan;

  update public.profiles set
    school = 'Government College Kottayam', course = 'B.Sc. Mathematics', year_of_study = 'Year 3',
    bio = 'Mathematics student who enjoys explaining calculus and probability. Wants to learn web development.',
    language = 'English', preferred_slot = 'Weekday mornings',
    preferred_format = 'Online or campus library', visibility = 'all_students',
    onboarding_complete = true
  where id = aisha;

  update public.profiles set
    school = 'University of Kerala', course = 'B.Sc. Computer Science', year_of_study = 'Year 1',
    bio = 'First-year student. Learns Python and databases, teaches Malayalam and school-level mathematics.',
    language = 'Malayalam', preferred_slot = 'Saturday mornings',
    preferred_format = 'In-person on campus', visibility = 'my_university',
    onboarding_complete = true
  where id = devi;

  update public.profiles set
    school = 'TKM College of Engineering', course = 'B.Tech CSE', year_of_study = 'Year 3',
    bio = 'Engineering student interested in operating systems and networks. Teaches discrete mathematics.',
    language = 'English', preferred_slot = 'Weekday evenings',
    preferred_format = 'Online only', visibility = 'all_students',
    onboarding_complete = true
  where id = joseph;

  update public.profiles set
    school = 'University of Kerala', course = 'BBA', year_of_study = 'Year 2',
    bio = 'Management student learning statistics and economics. Teaches business studies and English writing.',
    language = 'English', preferred_slot = 'Flexible schedule',
    preferred_format = 'Online or campus library', visibility = 'hidden',
    onboarding_complete = false
  where id = nadia;

  -- Academic background for the demo student, used by the programme engine.
  insert into public.student_academic
    (profile_id, qualification, stream, marks, subjects, exam, level, course_interest,
     district, budget, institution_type)
  values
    (me, 'Higher Secondary Certificate (10+2)', 'Science & Mathematics', 78,
     'Mathematics, Physics, Chemistry, Computer Science', 'KEAM', 'Undergraduate',
     'Computer Science', 'Kottayam', 40000, 'Autonomous college')
  on conflict (profile_id) do update set
    qualification = excluded.qualification, stream = excluded.stream, marks = excluded.marks,
    subjects = excluded.subjects, exam = excluded.exam, level = excluded.level,
    course_interest = excluded.course_interest, district = excluded.district,
    budget = excluded.budget, institution_type = excluded.institution_type;

  -- Subjects: role is teach/learn, level beginner/intermediate/advanced.
  delete from public.profile_subjects where profile_id in (admin_id, me, priya, rohan, aisha, devi, joseph, nadia);
  insert into public.profile_subjects (profile_id, subject_id, role, level)
  select v.profile_id, s.id, v.role::public.subject_role, v.level::public.skill_level
  from (values
    (me, 'Python Programming', 'teach', 'advanced'),
    (me, 'Databases', 'teach', 'intermediate'),
    (me, 'Data Structures', 'learn', 'beginner'),
    (me, 'Linear Algebra', 'learn', 'beginner'),
    (me, 'Discrete Mathematics', 'learn', 'beginner'),
    (priya, 'Data Structures', 'teach', 'advanced'),
    (priya, 'Linear Algebra', 'learn', 'beginner'),
    (priya, 'Databases', 'learn', 'beginner'),
    (priya, 'Algorithms', 'teach', 'advanced'),
    (priya, 'Python Programming', 'teach', 'intermediate'),
    (priya, 'Machine Learning', 'learn', 'beginner'),
    (rohan, 'Financial Accounting', 'teach', 'advanced'),
    (rohan, 'Business Studies', 'teach', 'intermediate'),
    (rohan, 'Python Programming', 'learn', 'beginner'),
    (rohan, 'Databases', 'learn', 'beginner'),
    (aisha, 'Calculus', 'teach', 'advanced'),
    (aisha, 'Probability Theory', 'teach', 'intermediate'),
    (aisha, 'Web Development', 'learn', 'beginner'),
    (devi, 'Malayalam', 'teach', 'advanced'),
    (devi, 'Mathematics', 'teach', 'intermediate'),
    (devi, 'Python Programming', 'learn', 'beginner'),
    (devi, 'Databases', 'learn', 'beginner'),
    (joseph, 'Discrete Mathematics', 'teach', 'advanced'),
    (joseph, 'Operating Systems', 'teach', 'intermediate'),
    (joseph, 'Python Programming', 'learn', 'beginner'),
    (joseph, 'Data Structures', 'learn', 'intermediate'),
    (nadia, 'Business Studies', 'teach', 'intermediate'),
    (nadia, 'English', 'teach', 'advanced'),
    (nadia, 'Statistics', 'learn', 'beginner')
  ) as v(profile_id, subject, role, level)
  join public.subjects s on s.name = v.subject;

  delete from public.profile_availability where profile_id in (admin_id, me, priya, rohan, aisha, devi, joseph, nadia);
  insert into public.profile_availability (profile_id, slot_id)
  select v.profile_id, a.id
  from (values
    (me, 'Weekday evenings'), (me, 'Weekend afternoons'),
    (priya, 'Weekday evenings'), (rohan, 'Weekend afternoons'),
    (aisha, 'Weekday mornings'), (devi, 'Saturday mornings'),
    (joseph, 'Weekday evenings'), (nadia, 'Flexible schedule')
  ) as v(profile_id, slot)
  join public.availability_slots a on a.label = v.slot;

  -- One outgoing pending request from the demo student, one accepted connection
  -- with a short conversation, and a declined request, so every state is visible.
  insert into public.connection_requests (id, sender_id, recipient_id, subject, message, status, created_at)
  values
    ('99999999-9999-4999-8999-999999999991', me, aisha, 'Linear Algebra',
     'I am revising eigenvalues for my BCA semester exam. Could we meet on a weekday evening?',
     'pending', now() - interval '2 days'),
    ('99999999-9999-4999-8999-999999999992', rohan, me, 'Python Programming',
     'I need to automate a small accounting report in Python. Would you help me get started?',
     'pending', now() - interval '6 days'),
    ('99999999-9999-4999-8999-999999999993', joseph, me, 'Databases',
     'Looking for a study partner for normalisation and SQL practice.',
     'pending', now() - interval '1 day')
  on conflict (id) do update set status = excluded.status, message = excluded.message;

  -- Accepting goes through an UPDATE so the database trigger opens the
  -- conversation exactly as it does for real users.
  update public.connection_requests set status = 'accepted'
   where id = '99999999-9999-4999-8999-999999999992';

  select c.id into conv from public.conversations c
   where c.request_id = '99999999-9999-4999-8999-999999999992';
  if conv is not null then
    delete from public.messages where messages.conversation_id = conv;
    insert into public.messages (conversation_id, sender_id, body, created_at)
    values
      (conv, rohan, 'Hi! Thanks for accepting. I mostly need help reading a CSV and summing columns.', now() - interval '5 days'),
      (conv, me, 'Happy to help. We can start with pandas and then move to a spreadsheet export.', now() - interval '5 days' + interval '20 minutes'),
      (conv, rohan, 'That sounds good. Are you free on Saturday afternoon?', now() - interval '4 days');
  end if;

  -- A safety report awaiting moderation, so the admin queue is not empty.
  insert into public.reports (id, reporter_id, reported_id, category, context, details, status, created_at)
  values
    ('aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaa1', priya, nadia, 'Commercial spam',
     'Connection request', 'The same copied message was sent to five people in one evening.', 'pending',
     now() - interval '3 days')
  on conflict (id) do nothing;
end $$;

commit;
