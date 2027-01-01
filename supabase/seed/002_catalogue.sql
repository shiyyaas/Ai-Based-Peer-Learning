-- CampusBridge catalogue seed: verified Kerala institutions and programmes.
--
-- Provenance
--   MGU  : UG CAP Prospectus 2026, Mahatma Gandhi University
--          https://cap.mgu.ac.in/ugcap/docs/UG_Prospectus.pdf
--          sha256 ccebe6461fed65e5c85dbc074d3585d760ec45451d8341573b50c2c00db1b590
--   KU   : FYUGP Prospectus 2026-27, University of Kerala
--          https://admissions.keralauniversity.ac.in/fyugp2026/pdfs/FYUGP_Prospectus_2026.pdf
--          sha256 f0f4d2ae19232c58e42955f3df646bd6e1a423b42f3d523831da046327ff2e99
--   KEAM : KEAM 2026 Prospectus, Commissioner for Entrance Examinations, Kerala
--          https://www.cee.kerala.gov.in/keam2026/pdf/Prospectus.pdf
--          sha256 48685825c071e095a9010cafd46d91316ae8f360c214bcbbb292bd673a6c5dab
--
-- Every eligibility rule below is a transcription of the quoted sentence in the
-- source prospectus. Institution descriptors come from the institutions' own
-- websites. Fees are left NULL because none of these documents publish a fee
-- that applies to every college; the UI shows "not published" instead of a guess.
-- Expiry is the end of the 2026-27 admission year.

begin;

insert into public.data_sources
  (title, publisher, url, edition, academic_year, retrieved_at, sha256, licence_note, is_official)
values
  ('UG CAP Prospectus 2026', 'Mahatma Gandhi University',
   'https://cap.mgu.ac.in/ugcap/docs/UG_Prospectus.pdf', 'UG CAP 2026', '2026-27',
   date '2026-12-29', 'ccebe6461fed65e5c85dbc074d3585d760ec45451d8341573b50c2c00db1b590',
   'Copyright Mahatma Gandhi University. Linked and quoted; the PDF is not redistributed.', true),
  ('FYUGP Prospectus 2026-27', 'University of Kerala',
   'https://admissions.keralauniversity.ac.in/fyugp2026/pdfs/FYUGP_Prospectus_2026.pdf',
   'FYUGP 2026-27', '2026-27', date '2026-12-29',
   'f0f4d2ae19232c58e42955f3df646bd6e1a423b42f3d523831da046327ff2e99',
   'Copyright University of Kerala. Linked and quoted; the PDF is not redistributed.', true),
  ('KEAM 2026 Prospectus', 'Commissioner for Entrance Examinations, Kerala',
   'https://www.cee.kerala.gov.in/keam2026/pdf/Prospectus.pdf', 'KEAM 2026', '2026-27',
   date '2026-12-29', '48685825c071e095a9010cafd46d91316ae8f360c214bcbbb292bd673a6c5dab',
   'Government of Kerala. Linked and quoted; the PDF is not redistributed.', true)
on conflict (publisher, title, academic_year) do update
  set sha256 = excluded.sha256, retrieved_at = excluded.retrieved_at, url = excluded.url;

do $$
declare
  mgu uuid;
  ku uuid;
  keam uuid;
  inst uuid;
  prog uuid;
begin
  select id into mgu from public.data_sources
   where publisher = 'Mahatma Gandhi University' and title = 'UG CAP Prospectus 2026';
  select id into ku from public.data_sources
   where publisher = 'University of Kerala' and title = 'FYUGP Prospectus 2026-27';
  select id into keam from public.data_sources
   where publisher = 'Commissioner for Entrance Examinations, Kerala' and title = 'KEAM 2026 Prospectus';

  -- ---------------------------------------------------------------- institutions
  insert into public.institutions
    (name, short_name, type, district, state, website, affiliation, description, status,
     source_id, academic_year, verified_at, expires_at)
  values
    ('Mahatma Gandhi University', 'MGU', 'public_university', 'Kottayam', 'Kerala',
     'https://www.mgu.ac.in', '',
     'State university headquartered at Athirampuzha, Kottayam. Undergraduate admissions to affiliated colleges run through the Centralised Admission Process (CAP).',
     'verified', mgu, '2026-27', timestamptz '2026-12-29 00:00:00+05:30', date '2027-06-30')
  on conflict (lower(name), lower(district)) do update
    set status = 'verified', source_id = excluded.source_id, verified_at = excluded.verified_at,
        expires_at = excluded.expires_at, description = excluded.description, website = excluded.website
  returning id into inst;

  insert into public.institutions
    (name, short_name, type, district, state, website, affiliation, description, status,
     source_id, academic_year, verified_at, expires_at)
  values
    ('St. Berchmans College', 'SBC', 'autonomous_college', 'Kottayam', 'Kerala',
     'https://sbcollege.ac.in', 'Mahatma Gandhi University',
     'Autonomous arts and science college in Changanassery, Kottayam district, affiliated to Mahatma Gandhi University.',
     'verified', mgu, '2026-27', timestamptz '2026-12-29 00:00:00+05:30', date '2027-06-30')
  on conflict (lower(name), lower(district)) do update
    set status = 'verified', source_id = excluded.source_id, verified_at = excluded.verified_at,
        expires_at = excluded.expires_at, description = excluded.description, website = excluded.website
  returning id into inst;

  insert into public.institutions
    (name, short_name, type, district, state, website, affiliation, description, status,
     source_id, academic_year, verified_at, expires_at)
  values
    ('Sacred Heart College, Thevara', 'SH', 'autonomous_college', 'Ernakulam', 'Kerala',
     'https://www.shcollege.ac.in', 'Mahatma Gandhi University',
     'Autonomous arts and science college in Thevara, Kochi, affiliated to Mahatma Gandhi University.',
     'verified', mgu, '2026-27', timestamptz '2026-12-29 00:00:00+05:30', date '2027-06-30')
  on conflict (lower(name), lower(district)) do update
    set status = 'verified', source_id = excluded.source_id, verified_at = excluded.verified_at,
        expires_at = excluded.expires_at, description = excluded.description, website = excluded.website
  returning id into inst;

  insert into public.institutions
    (name, short_name, type, district, state, website, affiliation, description, status,
     source_id, academic_year, verified_at, expires_at)
  values
    ('Government College Kottayam', 'GCK', 'affiliated_college', 'Kottayam', 'Kerala',
     'https://www.gckottayam.ac.in', 'Mahatma Gandhi University',
     'Government arts and science college at Nattakom, Kottayam, affiliated to Mahatma Gandhi University.',
     'verified', mgu, '2026-27', timestamptz '2026-12-29 00:00:00+05:30', date '2027-06-30')
  on conflict (lower(name), lower(district)) do update
    set status = 'verified', source_id = excluded.source_id, verified_at = excluded.verified_at,
        expires_at = excluded.expires_at, description = excluded.description, website = excluded.website
  returning id into inst;

  insert into public.institutions
    (name, short_name, type, district, state, website, affiliation, description, status,
     source_id, academic_year, verified_at, expires_at)
  values
    ('University of Kerala', 'KU', 'public_university', 'Thiruvananthapuram', 'Kerala',
     'https://www.keralauniversity.ac.in', '',
     'State university in Thiruvananthapuram. Four-year undergraduate programmes (FYUGP) are admitted centrally through the university admissions portal.',
     'verified', ku, '2026-27', timestamptz '2026-12-29 00:00:00+05:30', date '2027-06-30')
  on conflict (lower(name), lower(district)) do update
    set status = 'verified', source_id = excluded.source_id, verified_at = excluded.verified_at,
        expires_at = excluded.expires_at, description = excluded.description, website = excluded.website
  returning id into inst;

  insert into public.institutions
    (name, short_name, type, district, state, website, affiliation, description, status,
     source_id, academic_year, verified_at, expires_at)
  values
    ('TKM College of Engineering', 'TKMCE', 'autonomous_college', 'Kollam', 'Kerala',
     'https://www.tkmce.ac.in', 'APJ Abdul Kalam Technological University',
     'Autonomous engineering college in Karicode, Kollam, affiliated to APJ Abdul Kalam Technological University. B.Tech seats are allotted through the state entrance examination.',
     'verified', keam, '2026-27', timestamptz '2026-12-29 00:00:00+05:30', date '2027-06-30')
  on conflict (lower(name), lower(district)) do update
    set status = 'verified', source_id = excluded.source_id, verified_at = excluded.verified_at,
        expires_at = excluded.expires_at, description = excluded.description, website = excluded.website
  returning id into inst;

  -- ---------------------------------------------------------------- MGU programmes
  -- Rule: "Candidates shall be required to have passed the Plus Two/equivalent
  -- examination with Computer Science/Mathematics/Statistics/Accountancy/... as
  -- one of the optional subjects." (MGU UG CAP 2026, Faculty of Technology)
  for inst in
    select id from public.institutions
     where name in ('St. Berchmans College', 'Sacred Heart College, Thevara',
                    'Government College Kottayam')
  loop
    insert into public.programmes
      (institution_id, name, level, field, duration_months, mode, fee_amount, fee_notes,
       description, status, source_id, academic_year, verified_at, expires_at)
    values
      (inst, 'Bachelor in Computer Applications (Honours)', 'undergraduate', 'Computer Applications',
       48, 'full_time', null, 'Fee not published in the prospectus; confirm with the college.',
       'Four-year honours programme under the Faculty of Technology and Applied Sciences. Allotment through MGU CAP.',
       'verified', mgu, '2026-27', timestamptz '2026-12-29 00:00:00+05:30', date '2027-06-30')
    on conflict (institution_id, lower(name), academic_year) do update
      set status = 'verified', verified_at = excluded.verified_at, expires_at = excluded.expires_at
    returning id into prog;

    insert into public.eligibility_rules
      (programme_id, academic_year, criteria, rule_text, qualification_label,
       required_subjects, min_marks, entrance_exam, source_id, verified_at,
       effective_from, effective_to)
    values
      (prog, '2026-27',
       jsonb_build_object(
         'qualification', jsonb_build_array('higher_secondary'),
         'subjects_any', jsonb_build_array(jsonb_build_array(
            'Computer Science', 'Mathematics', 'Statistics', 'Accountancy', 'Informatics Practices')),
         'notes', 'The prospectus also accepts Accountancy variants (with AFS, Computer Accounting, Computer Applications or Computer Science). They are treated as Accountancy here.'),
       'Candidates shall be required to have passed the Plus Two/equivalent examination with Computer Science/Mathematics/Statistics/Accountancy/Accountancy with AFS/Accountancy with Computer Accounting/Accountancy with Computer Applications/Accountancy with Computer Science/Informatics Practices as one of the optional subjects.',
       'Higher Secondary Certificate (10+2)', array['Computer Science','Mathematics','Statistics','Accountancy'], null, '',
       mgu, timestamptz '2026-12-29 00:00:00+05:30', date '2026-05-01', date '2027-06-30')
    on conflict (programme_id, academic_year) do update set criteria = excluded.criteria,
      rule_text = excluded.rule_text, source_id = excluded.source_id, verified_at = excluded.verified_at;

    -- Rule: "passed the Plus Two/equivalent examination in science stream with
    -- Mathematics/Computer Science/Informatics practices as compulsory subjects."
    insert into public.programmes
      (institution_id, name, level, field, duration_months, mode, fee_amount, fee_notes,
       description, status, source_id, academic_year, verified_at, expires_at)
    values
      (inst, 'B.Sc. (Honours) Computer Science', 'undergraduate', 'Computer Science',
       48, 'full_time', null, 'Fee not published in the prospectus; confirm with the college.',
       'Four-year honours programme in computer science, admitted through MGU CAP.',
       'verified', mgu, '2026-27', timestamptz '2026-12-29 00:00:00+05:30', date '2027-06-30')
    on conflict (institution_id, lower(name), academic_year) do update
      set status = 'verified', verified_at = excluded.verified_at, expires_at = excluded.expires_at
    returning id into prog;

    insert into public.eligibility_rules
      (programme_id, academic_year, criteria, rule_text, qualification_label,
       required_subjects, min_marks, entrance_exam, source_id, verified_at,
       effective_from, effective_to)
    values
      (prog, '2026-27',
       jsonb_build_object(
         'qualification', jsonb_build_array('higher_secondary'),
         'stream_any', jsonb_build_array('science'),
         'subjects_any', jsonb_build_array(jsonb_build_array(
            'Mathematics', 'Computer Science', 'Informatics Practices'))),
       'Candidates shall be required to have passed the Plus Two/equivalent examination in science stream with Mathematics/Computer Science/Informatics practices as compulsory subjects.',
       'Higher Secondary Certificate (10+2)', array['Mathematics'], null, '',
       mgu, timestamptz '2026-12-29 00:00:00+05:30', date '2026-05-01', date '2027-06-30')
    on conflict (programme_id, academic_year) do update set criteria = excluded.criteria,
      rule_text = excluded.rule_text, source_id = excluded.source_id, verified_at = excluded.verified_at;

    -- Rule: B.Com Honours is limited to Book-Keeping and Accountancy plus two
    -- named subjects. The "any two of" half is recorded in notes only.
    insert into public.programmes
      (institution_id, name, level, field, duration_months, mode, fee_amount, fee_notes,
       description, status, source_id, academic_year, verified_at, expires_at)
    values
      (inst, 'B.Com. (Honours)', 'undergraduate', 'Commerce',
       48, 'full_time', null, 'Fee not published in the prospectus; confirm with the college.',
       'Four-year honours programme under the Faculty of Commerce, admitted through MGU CAP.',
       'verified', mgu, '2026-27', timestamptz '2026-12-29 00:00:00+05:30', date '2027-06-30')
    on conflict (institution_id, lower(name), academic_year) do update
      set status = 'verified', verified_at = excluded.verified_at, expires_at = excluded.expires_at
    returning id into prog;

    insert into public.eligibility_rules
      (programme_id, academic_year, criteria, rule_text, qualification_label,
       required_subjects, min_marks, entrance_exam, source_id, verified_at,
       effective_from, effective_to)
    values
      (prog, '2026-27',
       jsonb_build_object(
         'qualification', jsonb_build_array('higher_secondary'),
         'subjects_all', jsonb_build_array('Book-Keeping and Accountancy'),
         'notes', 'The rule also requires any two of Commerce, Commercial Correspondence, Economics, Business Studies, Mathematics, Computer Science, Informatics Practice or Management, or a 45% aggregate without them.',
         'unmodelled', jsonb_build_array(
            'any two of the listed optional subjects',
            'the 45% aggregate alternative'),
         'min_marks_alternative', 45),
       'Admission to the B.Com Honours Degree Programmes shall be open only to candidates who have passed the Plus Two or equivalent examination recognized by this University with Book-Keeping and Accountancy and any two of the following subjects ... OR Have passed Plus Two ... with other subjects under Part III optional subjects provided they have secured 45% of the aggregate marks.',
       'Higher Secondary Certificate (10+2)', array['Book-Keeping and Accountancy'], null, '',
       mgu, timestamptz '2026-12-29 00:00:00+05:30', date '2026-05-01', date '2027-06-30')
    on conflict (programme_id, academic_year) do update set criteria = excluded.criteria,
      rule_text = excluded.rule_text, source_id = excluded.source_id, verified_at = excluded.verified_at;
  end loop;

  -- Rule: "passed the Plus Two/equivalent examination with Mathematics as one of
  -- the optional subjects or Mathematics as one of the subjects in Commerce group."
  select id into inst from public.institutions where name = 'St. Berchmans College';
  insert into public.programmes
    (institution_id, name, level, field, duration_months, mode, fee_amount, fee_notes,
     description, status, source_id, academic_year, verified_at, expires_at)
  values
    (inst, 'B.Sc. (Honours) Mathematics', 'undergraduate', 'Mathematics', 48, 'full_time', null,
     'Fee not published in the prospectus; confirm with the college.',
     'Four-year honours programme in mathematics, admitted through MGU CAP.',
     'verified', mgu, '2026-27', timestamptz '2026-12-29 00:00:00+05:30', date '2027-06-30')
  on conflict (institution_id, lower(name), academic_year) do update
    set status = 'verified', verified_at = excluded.verified_at, expires_at = excluded.expires_at
  returning id into prog;

  insert into public.eligibility_rules
    (programme_id, academic_year, criteria, rule_text, qualification_label,
     required_subjects, min_marks, entrance_exam, source_id, verified_at,
     effective_from, effective_to)
  values
    (prog, '2026-27',
     jsonb_build_object(
       'qualification', jsonb_build_array('higher_secondary'),
       'subjects_any', jsonb_build_array(jsonb_build_array('Mathematics'))),
     'Candidates shall be required to have passed the Plus Two/equivalent examination with Mathematics as one of the optional subjects or Mathematics as one of the subjects in Commerce group.',
     'Higher Secondary Certificate (10+2)', array['Mathematics'], null, '',
     mgu, timestamptz '2026-12-29 00:00:00+05:30', date '2026-05-01', date '2027-06-30')
  on conflict (programme_id, academic_year) do update set criteria = excluded.criteria,
    rule_text = excluded.rule_text, source_id = excluded.source_id, verified_at = excluded.verified_at;

  -- ---------------------------------------------------------------- University of Kerala
  select id into inst from public.institutions where name = 'University of Kerala';

  -- Rule: "A pass in Higher Secondary (Science stream) ... with Computer Science/
  -- Computer Application/Mathematics/Informatics practices (IP)/Information
  -- Technology as one of the optional subjects." (KU FYUGP 2026-27, item 11)
  insert into public.programmes
    (institution_id, name, level, field, duration_months, mode, fee_amount, fee_notes,
     description, status, source_id, academic_year, verified_at, expires_at)
  values
    (inst, 'B.Sc. Computer Science', 'undergraduate', 'Computer Science', 48, 'full_time', null,
     'Fee not published in the prospectus; confirm with the university.',
     'Four-year undergraduate programme under the FYUGP scheme; admission through the University of Kerala online admissions portal.',
     'verified', ku, '2026-27', timestamptz '2026-12-29 00:00:00+05:30', date '2027-06-30')
  on conflict (institution_id, lower(name), academic_year) do update
    set status = 'verified', verified_at = excluded.verified_at, expires_at = excluded.expires_at
  returning id into prog;

  insert into public.eligibility_rules
    (programme_id, academic_year, criteria, rule_text, qualification_label,
     required_subjects, min_marks, entrance_exam, source_id, verified_at,
     effective_from, effective_to)
  values
    (prog, '2026-27',
     jsonb_build_object(
       'qualification', jsonb_build_array('higher_secondary'),
       'stream_any', jsonb_build_array('science'),
       'subjects_any', jsonb_build_array(jsonb_build_array(
          'Computer Science', 'Computer Application', 'Mathematics',
          'Informatics Practices', 'Information Technology'))),
     'A pass in Higher Secondary (Science stream) or any other examination recognized as equivalent thereto by the University of Kerala with Computer Science/Computer Application/Mathematics/Informatics practices (IP)/Information Technology as one of the optional subjects.',
     'Higher Secondary Certificate (10+2)', array['Computer Science'], null, '',
     ku, timestamptz '2026-12-29 00:00:00+05:30', date '2026-05-01', date '2027-06-30')
  on conflict (programme_id, academic_year) do update set criteria = excluded.criteria,
    rule_text = excluded.rule_text, source_id = excluded.source_id, verified_at = excluded.verified_at;

  -- Rule: "A pass in Higher Secondary ... with Computer Science / Computer
  -- Applications / Mathematics / Informatics practices (IP) / Information
  -- Technology as one of the optional subjects." (item 13)
  insert into public.programmes
    (institution_id, name, level, field, duration_months, mode, fee_amount, fee_notes,
     description, status, source_id, academic_year, verified_at, expires_at)
  values
    (inst, 'BCA Computer Applications', 'undergraduate', 'Computer Applications', 48, 'full_time', null,
     'Fee not published in the prospectus; confirm with the university.',
     'Bachelor of Computer Applications under the FYUGP scheme at the University of Kerala.',
     'verified', ku, '2026-27', timestamptz '2026-12-29 00:00:00+05:30', date '2027-06-30')
  on conflict (institution_id, lower(name), academic_year) do update
    set status = 'verified', verified_at = excluded.verified_at, expires_at = excluded.expires_at
  returning id into prog;

  insert into public.eligibility_rules
    (programme_id, academic_year, criteria, rule_text, qualification_label,
     required_subjects, min_marks, entrance_exam, source_id, verified_at,
     effective_from, effective_to)
  values
    (prog, '2026-27',
     jsonb_build_object(
       'qualification', jsonb_build_array('higher_secondary'),
       'subjects_any', jsonb_build_array(jsonb_build_array(
          'Computer Science', 'Computer Applications', 'Mathematics',
          'Informatics Practices', 'Information Technology'))),
     'A pass in Higher Secondary or any other examination recognized as equivalent thereto by the University of Kerala with Computer Science / Computer Applications / Mathematics / Informatics practices (IP) / Information Technology as one of the optional subjects.',
     'Higher Secondary Certificate (10+2)', array['Computer Science'], null, '',
     ku, timestamptz '2026-12-29 00:00:00+05:30', date '2026-05-01', date '2027-06-30')
  on conflict (programme_id, academic_year) do update set criteria = excluded.criteria,
    rule_text = excluded.rule_text, source_id = excluded.source_id, verified_at = excluded.verified_at;

  -- Rule: "any subject combination with a minimum of 45% marks in aggregate." (item 14)
  insert into public.programmes
    (institution_id, name, level, field, duration_months, mode, fee_amount, fee_notes,
     description, status, source_id, academic_year, verified_at, expires_at)
  values
    (inst, 'Bachelor of Business Administration (BBA)', 'undergraduate', 'Management',
     48, 'full_time', null, 'Fee not published in the prospectus; confirm with the university.',
     'Four-year management programme under the FYUGP scheme with an aggregate-marks eligibility rule.',
     'verified', ku, '2026-27', timestamptz '2026-12-29 00:00:00+05:30', date '2027-06-30')
  on conflict (institution_id, lower(name), academic_year) do update
    set status = 'verified', verified_at = excluded.verified_at, expires_at = excluded.expires_at
  returning id into prog;

  insert into public.eligibility_rules
    (programme_id, academic_year, criteria, rule_text, qualification_label,
     required_subjects, min_marks, entrance_exam, source_id, verified_at,
     effective_from, effective_to)
  values
    (prog, '2026-27',
     jsonb_build_object('qualification', jsonb_build_array('higher_secondary'), 'min_marks', 45),
     'A pass in Higher Secondary or any other Examination accepted by the University as equivalent thereto with any subject combination with a minimum of 45% marks in aggregate.',
     'Higher Secondary Certificate (10+2)', array[]::text[], 45, '',
     ku, timestamptz '2026-12-29 00:00:00+05:30', date '2026-05-01', date '2027-06-30')
  on conflict (programme_id, academic_year) do update set criteria = excluded.criteria,
    rule_text = excluded.rule_text, source_id = excluded.source_id, verified_at = excluded.verified_at;

  -- ---------------------------------------------------------------- KTU via KEAM
  select id into inst from public.institutions where name = 'TKM College of Engineering';

  -- Rule: KEAM 2026 clause 6.2.2 for B.Tech plus the entrance examination.
  insert into public.programmes
    (institution_id, name, level, field, duration_months, mode, fee_amount, fee_notes,
     description, status, source_id, academic_year, verified_at, expires_at)
  values
    (inst, 'B.Tech Computer Science and Engineering', 'undergraduate', 'Engineering',
     48, 'full_time', null,
     'Fee depends on seat category and is not fixed by the prospectus.',
     'Four-year B.Tech programme under APJ Abdul Kalam Technological University; seats allotted through the state entrance examination.',
     'verified', keam, '2026-27', timestamptz '2026-12-29 00:00:00+05:30', date '2027-06-30')
  on conflict (institution_id, lower(name), academic_year) do update
    set status = 'verified', verified_at = excluded.verified_at, expires_at = excluded.expires_at
  returning id into prog;

  insert into public.eligibility_rules
    (programme_id, academic_year, criteria, rule_text, qualification_label,
     required_subjects, min_marks, entrance_exam, source_id, verified_at,
     effective_from, effective_to)
  values
    (prog, '2026-27',
     jsonb_build_object(
       'qualification', jsonb_build_array('higher_secondary'),
       'stream_any', jsonb_build_array('science'),
       'subjects_all', jsonb_build_array('Physics', 'Mathematics'),
       'subjects_any', jsonb_build_array(jsonb_build_array(
          'Chemistry', 'Computer Science', 'Biotechnology', 'Biology')),
       'min_marks', 45,
       'exam', jsonb_build_object('name', 'KEAM'),
       'notes', 'The 45% requirement applies to Physics, Chemistry and Mathematics put together, and the 17-year minimum age is also required.',
       'unmodelled', jsonb_build_array(
          'marks in Physics, Chemistry and Mathematics taken together',
          'the 17-year minimum age')),
     'Candidates who have passed Higher Secondary Examination, Kerala, or Examinations recognized as equivalent thereto, with Physics and Mathematics as compulsory subjects and Chemistry as one of the optional subjects with atleast 45% marks put together in the above subjects are eligible for admission. ... Applicants should have completed 17 years of age as on the 31st December 2026.',
     'Higher Secondary Certificate (10+2)', array['Physics','Mathematics','Chemistry'], 45, 'KEAM',
     keam, timestamptz '2026-12-29 00:00:00+05:30', date '2026-05-01', date '2027-06-30')
  on conflict (programme_id, academic_year) do update set criteria = excluded.criteria,
    rule_text = excluded.rule_text, source_id = excluded.source_id, verified_at = excluded.verified_at;

end $$;

commit;
