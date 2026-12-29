# R01 — Existing software and implementations

**Status:** Complete. **Date:** 29 December 2026.
**Question:** what already covers peer learning, college discovery, or both — and
what can we legally and practically reuse?

## Executive summary

- Neither module is novel. Peer tutoring products (Knack, Schoolhouse.world),
  study-community products (StudyStream), college discovery products (Shiksha,
  Careers360, Collegedunia) and a Kerala government career portal (Career
  Prayanam) all exist.
- The overlap also exists. Unibuddy matches incoming students inside a
  university community by subject, origin and interests — but its matching is
  explicitly **one-way** and social, not academic teach/learn matching.
- Open-source student projects implement the same features we plan at a much
  smaller scale, and their code is instructive in both directions: the better
  ones show a workable request/accept/message state machine and an explainable
  weighted score; the weaker ones show exactly the mistakes to avoid
  (label-encoded categorical features treated as distances, one-way-only
  ranking, credentials in source, a login that never checks a password).
- The strongest Indian reference is Avanti's college-predictor. It is GPL-3.0,
  unusually well documented, and its own audit notes read like a list of the data
  traps any Indian college recommender will hit: state-rank vs all-India-rank,
  counselling-round depth, private colleges tagged as government, stale extracted
  files.
- Reuse: **patterns and data governance, not code**. Three of the four closest
  repositories have no licence at all, and the licensed ones are GPL-3.0, which
  would force our project under GPL if we copied code.

## Research objectives

1. Identify the closest products and repositories for each module and for the
   combination.
2. Read actual implementations, not README claims, where a repository exists.
3. Record licence and reuse terms.
4. Decide what to reuse, adapt, or build.

## Method

- GitHub repository search (`study buddy matching students`, `skill swap student
  platform`, `reciprocal recommendation`) and direct inspection of repositories
  named in the v1.0 plan.
- File-level reading of models, routes and scoring code through the GitHub API and
  raw file URLs at the default branch on 2026-12-29 (E4).
- Product pages and help-centre articles read for capability only (E3).
- Official portals for the Kerala and national context (E1).

## Existing software

### Peer learning, tutoring and study partnership

| Product | What it does (verified text) | Evidence | Relevance to us |
|---|---|---|---|
| [Knack](https://www.joinknack.com/students) | Free peer tutoring paid by the school; "Find tutors who aced your exact course"; "Request help in your course(s) and interested tutors will reach out"; online or in person | E3 | Course-level tutor eligibility and a request/broadcast model rather than a ranked match list |
| [Schoolhouse.world](https://schoolhouse.world/faq/en/article/what-is-peer-tutoring-on-schoolhouseworld-1chutdl) | "peer tutoring in small groups"; learners join sessions; tutors "get certified to host tutoring sessions" | E3 | Group sessions and tutor certification; shows the safety and quality problem at global scale |
| [Unibuddy — Social Matching](https://help.unibuddy.co/en/articles/16354442-meet-your-future-uni-friends-with-social-matching-in-community) | Up to three matches weekly from profile subject, origin and hobbies; "Matching is only one-way"; AI ice-breakers; a banner explains why the pair was matched | E3 | Closest existing "match students" feature; one-way and social, with an explanation pattern we can borrow |
| [StudyStream / StudyTogether](https://www.studytogether.com/) | Virtual study rooms and study community | E3 | Focus/accountability rooms, not academic matching; not direct competition |
| StudyPair, StudyBuddy (app-store listings) | Profile discovery, mutual matching, messaging, block/report | E3 | Feature baseline for safety controls; no algorithm evidence |

### College and programme discovery

| Product | What it does (verified text) | Evidence | Relevance |
|---|---|---|---|
| [Shiksha](https://www.shiksha.com/college-admission-counselling) | "Shortlist colleges based on your score, location & budget"; human counselling; "15K+ colleges, pan India" | E3 | Score/fee/location filters plus human counselling; the data volume is a moat we cannot match |
| [Careers360](https://university.careers360.com/college-predictor) | Exam-based college predictor with specialisation filters and comparison | E3 | Rank-based prediction, not eligibility checking |
| Collegedunia | College and course discovery with examination information | E3 | Comparison UX reference |
| [Career Prayanam (Kerala)](https://careerprayanam.education.kerala.gov.in/) | State portal: 400+ careers, about 900 institutions at launch; eligibility, courses, institutions, fees, admission method, scholarships, employers; updated daily; no login | E1 (news + portal) | **The most important Kerala reference.** Much of our college-discovery scope is already public and free |
| [UGC fake universities list](https://www.ugc.gov.in/universitydetails/Fakeuniversity) | Official state-wise list (February 2026 version) including two Kerala entries | E1 | A verification feature we can copy as data, not as a product |

Career Prayanam was launched on 29 October 2025 by the General Education
Department with UNICEF and KITE support ([The Hindu](https://www.thehindu.com/news/national/kerala/minister-opens-online-career-guidance-portal/article70217296.ece)).
By November 2026 a Malayalam report described 500+ careers and 1,500+
institutions ([Mathrubhumi](https://www.mathrubhumi.com/education/news/kerala-career-prayanam-portal-education-job-e3sg5rku)).
Two facts matter for positioning: it is a *government information portal*, not a
personalised recommender; and its content is written for school leavers before
admission, not for a student deciding between offers.

### Open-source implementations inspected

| Repository | Licence | Stack / size | What the code actually does | What to take |
|---|---|---|---|---|
| [sahilppatel1807/skill_swap](https://github.com/sahilppatel1807/skill_swap) | **None** (all rights reserved by default) | Flask, Flask-SQLAlchemy, Alembic, 57 files | `User`, `Skill(name, category, level)`, `Request(status pending/accepted/declined, from/to user, message)`, `Message`; `users_have_accepted_connection()` defines a connection as *any* accepted request between two users; accepting one request auto-accepts other pending requests between the same pair; PBKDF2 password hashing; ERD, user stories, test report; unit and Selenium tests | The request state machine and the "connection = accepted request" rule; a realistic amount of documentation for a student project |
| [Padasdaf/Study-Buddy](https://github.com/Padasdaf/Study-Buddy) | **None** | Django + scikit-learn, 217 files (committed `__pycache__` and `db.sqlite3`) | Per-course KMeans clustering, then Euclidean distance on `gender`, `preferred_study_time`, `personality`, `learning_style` after `LabelEncoder` + `StandardScaler`; returns the five nearest; reads the "current user" from the last CSV row and waits for file changes | A negative example: label-encoded gender has no metric meaning; no availability or teaching direction; no evaluation |
| [ASHRITHAPENKE/StudyBuddyMatchingWithAI](https://github.com/ASHRITHAPENKE/StudyBuddyMatchingWithAI) | **None** | FastAPI, 13 files, unit tests | Weighted score: `difflib` string similarity on goal, exact match on study time and study type, Jaccard on personality traits; weights in `config.json`; minimum score threshold; returns one best match with `reasoning` and matched/conflicting attributes | The explanation shape (matched vs conflicting attributes) and configurable weights |
| [ubc/compair](https://github.com/ubc/compair) | GPL-3.0 | Python/Django, active since 2013 | Peer review of student work with pluggable **pair generators** (`random`, `adaptive`, `adaptive_min_delta`) and **scoring** (`comparative_judgement`, `elo_rating`, `true_skill_rating`) | The idea that pairing policy is a replaceable component with its own tests — not the code |
| [avantifellows/college-predictor](https://github.com/avantifellows/college-predictor) | GPL-3.0 | Next.js, 353 files, active | Exam/category/round/gender/home-state cutoff lookup; 514 exams in `data-sources/exams_cleaned.csv`; `data-sources/curated_programmes.csv` carries per-programme `admission`, `exams`, `class12_merit`, `admission_note`, `admission_source`; `VERSIONS.json` records per-file version, row count and SHA-256; `docs/NEET_SOURCE_OF_TRUTH.md` documents per-state data bugs | **Data governance patterns**: per-record source URLs, version and hash registry, explicit rank-space and round metadata, a known-bug ledger |
| [Harsh19012003/Dronacharya](https://github.com/Harsh19012003/Dronacharya) | **None** | Flask + SQLite, 23 files | College shortlist by CET/JEE marks, branches and geolocation using a 2020 CET cutoff CSV imported into SQLite | A cautionary example: SMTP password committed in `app.py`, a login path that loops over users and never verifies the password, an unused geocoding key in comments |
| [recommenders-team/recommenders](https://github.com/recommenders-team/recommenders) | MIT | Python, large | Reference implementations and notebooks for classic recommenders | Available later for baselines; oversized for a BCA project (see R14) |

#### Detail: what Avanti's audit documents tell us (E4)

`docs/NEET_SOURCE_OF_TRUTH.md` is a per-state ledger of which pipeline won and
why. Its cross-cutting lessons transfer directly:

1. "Govt is not a reliable tag in either raw source" — a fee-based classifier or
   a curated roster is needed.
2. Rank spaces differ (All-India Rank vs state merit rank) and need conversion.
3. Counselling round depth is "the biggest cross-state confound" and should be
   recorded per row.
4. Sub-pools (PwD, NRI, management, earmarked) must be excluded from base
   category floors or they leak into results.
5. Extracted files can be stale relative to raw sources; regenerate and diff.

These are not our findings about Kerala, but they predict the failure modes we
must design against in [R05](R05-education-data.md) and [R12](R12-catalogue-maintenance.md).

## Comparison matrix

| Capability | Knack | Schoolhouse | Unibuddy | Career Prayanam | skill_swap | Study-Buddy | StudyBuddy AI | Avanti | Our plan |
|---|---|---|---|---|---|---|---|---|---|
| Student academic profile | course | subject | subject/origin/interests | – | skills + level | course + traits | goal/time/type/personality | – | subjects + level + availability |
| Teach **and** learn direction | tutor only | tutor/learner | – | – | offer/request | – | – | – | both, per subject |
| Ranked peer recommendations | request/broadcast | browse sessions | 3/week, one-way | – | search/filter | k-means | 1 best | – | ranked list, reciprocal score |
| Explanation of match | – | – | banner why matched | – | – | – | matched/conflicting attributes | cutoff shown | per-factor reasons |
| Programme eligibility check | – | – | – | information only | – | – | – | cutoff-based | rule engine, three-valued |
| Provenance per record | – | – | – | curated | – | – | – | source URL + version/hash | source, date, verified flag |
| Kerala focus | – | – | – | **yes** | – | – | – | partial (KEAM builder) | **yes** |
| Licence for reuse | proprietary | proprietary | proprietary | gov portal, no stated open licence | **none** | **none** | **none** | GPL-3.0 | – |

## Findings

1. **Feature parity is achievable; data parity is not.** Shiksha claims 15,000+
   colleges. We cannot approach that. The only defensible data position is a
   small, verified, Kerala-specific catalogue with visible sources.
2. **The combination exists, but not as academic matching.** Unibuddy proves
   students want peer connection around study choices; its one-way social
   matching is a different product with a different claim.
3. **Government portals cover information, not personalisation.** Career
   Prayanam answers "what exists". It does not answer "which of these fits my
   marks, subjects and budget, and who else is going there".
4. **Student projects converge on the same shallow design.** The inspected
   repositories implement search/filter or a single weighted score; none
   evaluates ranking quality, none handles cold start, and several have no
   licence.
5. **The best-documented Indian implementation is GPL-3.0.** Reading it is
   legitimate; copying code into our repository would relicense the project.

## Limitations and gaps

- Product capabilities are vendor-reported (E3). No account was created, no
  session booked, no vendor algorithm tested.
- No Indian peer-tutoring product at Knack's scale was found; absence of evidence
  is not evidence of absence.
- Star counts change and are recorded only as context, never as quality evidence.
- Licence status was read from repository metadata. "None" means no licence file
  was detected, which under default copyright grants no reuse permission.

## Recommended decisions

| Decision | Choice | Reason |
|---|---|---|
| Reuse of peer-module code | None; re-implement, using skill_swap's state machine as a pattern | No licence; and our flow differs (explanation-first, one-way mode) |
| Reuse of college-predictor code | None | GPL-3.0 would force GPL; we also deliberately avoid cutoff prediction |
| Reuse of Avanti's practices | Adopt: per-record source URL, version and hash registry, bug ledger | E4 evidence that these prevent published errors |
| Competitor framing | Position against Career Prayanam (information) and Unibuddy (social matching), not Shiksha's catalogue size | Evidence-based and honest |
| Study rooms and group sessions | Out of MVP scope | Knack and Schoolhouse show group formats need moderation capacity we do not have |

## Implementation implications

- Build the request/accept/message state machine explicitly, with the states seen
  in skill_swap plus `expired` and `blocked`.
- Every catalogue row needs `source_url`, `retrieved_at`, `verified_by` and
  `rule_version` from day one; retrofitting provenance is expensive.
- Do not put a college count in any user-facing claim.

## Evidence ledger

| Source | Level | Accessed | Claim supported | Reuse terms |
|---|---|---|---|---|
| [joinknack.com/students](https://www.joinknack.com/students) | E3 | 2026-12-29 | Free peer tutoring paid by school; exact-course tutors; request model | Quote, link |
| [Schoolhouse FAQ](https://schoolhouse.world/faq/en/article/what-is-peer-tutoring-on-schoolhouseworld-1chutdl) | E3 | 2026-12-29 | Small-group peer tutoring; tutor certification | Quote, link |
| [Unibuddy help article](https://help.unibuddy.co/en/articles/16354442-meet-your-future-uni-friends-with-social-matching-in-community) | E3 | 2026-12-29 | Up to three weekly matches; one-way matching | Quote, link |
| [Shiksha counselling](https://www.shiksha.com/college-admission-counselling) | E3 | 2026-12-29 | Score/location/budget shortlist; 15K+ colleges | Quote, link |
| [Careers360 predictor](https://university.careers360.com/college-predictor) | E3 | 2026-12-29 | Exam-based predictor exists | Quote, link |
| [Career Prayanam portal](https://careerprayanam.education.kerala.gov.in/) | E1 | 2026-12-29 | Kerala government career and education portal | Link, summarise |
| [The Hindu, 29 Oct 2025](https://www.thehindu.com/news/national/kerala/minister-opens-online-career-guidance-portal/article70217296.ece) | E1 (news) | 2026-12-29 | Launch date; 400+ careers; about 900 institutions; UNICEF and KITE | Quote, link |
| [Mathrubhumi, 16 Nov 2026](https://www.mathrubhumi.com/education/news/kerala-career-prayanam-portal-education-job-e3sg5rku) | E1 (news, Malayalam) | 2026-12-29 | 500+ careers; 1,500+ institutions; daily updates | Summarise, link |
| [UGC fake universities](https://www.ugc.gov.in/universitydetails/Fakeuniversity) | E1 | 2026-12-29 | Official fake-university list, February 2026 | Link; data reuse subject to UGC terms |
| [skill_swap](https://github.com/sahilppatel1807/skill_swap) | E4 | 2026-12-29 | Request/connection model, stack | No licence — no reuse |
| [Study-Buddy](https://github.com/Padasdaf/Study-Buddy) | E4 | 2026-12-29 | KMeans plus Euclidean distance on label-encoded traits | No licence — no reuse |
| [StudyBuddyMatchingWithAI](https://github.com/ASHRITHAPENKE/StudyBuddyMatchingWithAI) | E4 | 2026-12-29 | Weighted score with explanations | No licence — no reuse |
| [ComPAIR](https://github.com/ubc/compair) | E4 | 2026-12-29 | Pluggable pair generators and scoring | GPL-3.0 |
| [college-predictor](https://github.com/avantifellows/college-predictor) | E4 | 2026-12-29 | Data versioning, audit ledger, programme schema | GPL-3.0 |
| [Dronacharya](https://github.com/Harsh19012003/Dronacharya) | E4 | 2026-12-29 | Security anti-patterns | No licence — no reuse |
| [recommenders](https://github.com/recommenders-team/recommenders) | E4 | 2026-12-29 | Library scope | MIT |
