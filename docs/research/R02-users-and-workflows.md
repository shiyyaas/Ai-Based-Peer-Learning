# R02 — Students, needs and workflows

**Status:** Complete, with a stated limitation: no primary interviews were
conducted. **Date:** 29 December 2026.

## Executive summary

- Peer tutoring works, but modestly and conditionally. A 2024 meta-analysis of 27
  experimental and quasi-experimental studies reports a moderate positive effect
  on college students' academic performance (g = 0.480), with a significantly
  larger effect for *individualised* tutoring and for studies conducted in Asia.
  Reviews also stress that implementation quality decides the outcome.
- Peer support does more than raise marks. In a 446-student survey, reciprocal
  peer *mentoring* improved social integration more than peer tutoring did, while
  non-reciprocal peer *tutoring* improved academic integration more. The authors
  caution that groups were self-selected and the data self-reported.
- Motivation is the binding constraint, not matching. The Kyoto group's peer-helper
  system matched students successfully but found help-seeking and help-giving
  effort limited by learner motivation without instructor guidance.
- Our users are not one population. A first-year BCA student who needs help, a
  strong student who will help occasionally, and a Plus Two leaver choosing a
  degree have different tasks, different data and different reasons to return.
- Kerala context matters more than the generic framing suggests: undergraduate
  admission runs through a centralised preference list (MGU CAP), and the state
  already publishes career and institution information (Career Prayanam). Our
  value has to be personalisation and peer connection, not information volume.

## Research objectives

1. Describe who the users are and what they are trying to do.
2. Map the two journeys and their failure points.
3. Derive a feature priority that is justified, not assumed.
4. State which assumptions still need primary evidence and how to get it.

## Method and evidence limits

Evidence comes from peer-reviewed studies (E2) and product/official sources (E3,
E1). No interviews, surveys or usability tests were run for this study. Every
statement below about *our* users is therefore a hypothesis derived from that
evidence, marked accordingly. A validation plan is in the last section.

## Existing software and implementations

User needs were triangulated from product behaviour as well as literature. Each
product encodes a different assumption about what students want.

| Software | Assumed need | Evidence | What we take |
|---|---|---|---|
| [Knack](https://www.joinknack.com/students) | "I need help in this course now" | E3 | Ask-first entry point; course-level specificity |
| [Schoolhouse.world](https://schoolhouse.world/faq/en/article/what-is-peer-tutoring-on-schoolhouseworld-1chutdl) | "I want a free session with a certified peer" | E3 | Certification as a quality signal (not in MVP) |
| [Unibuddy](https://help.unibuddy.co/en/articles/16354442-meet-your-future-uni-friends-with-social-matching-in-community) | "I want to meet people like me on my course" | E3 | Explanation banner; weekly cadence |
| [Career Prayanam](https://careerprayanam.education.kerala.gov.in/) | "Tell me what exists and how to enter" | E1 | The information baseline our programme module must beat |
| [Shiksha](https://www.shiksha.com/college-admission-counselling) | "Shortlist by score, budget, location" | E3 | The three preference dimensions students use |
| [skill_swap](https://github.com/sahilppatel1807/skill_swap) | "I can offer a skill and request another" | E4 | Per-subject offer/request modelling |

## What the evidence says

| Finding | Source | Level | Implication |
|---|---|---|---|
| Peer tutoring has a moderate positive effect on college academic performance (g = 0.480 across 27 studies); individualised tutoring, social science/sports science, and Asian settings show larger effects | Zhang et al., *Asia-Pacific Education Researcher* (2024/2025) | E2 | Individual or small-pair matching is the right first format; group sessions are not obviously better |
| Peer tutoring can benefit both tutee and tutor, but average effect sizes are generally modest and depend on organisation | Topping, *Peer tutoring: old method, new developments* (2015) | E2 | Do not promise grade improvements; design for good implementation (structure, criteria, follow-up) |
| Reciprocal peer mentoring improved social integration; non-reciprocal peer tutoring improved academic integration; effects measured by self-report in self-selected groups | Byl & Topping, *Studies in Educational Evaluation* (2023) | E2 | Support both reciprocal and one-way modes; measure both academic and social outcomes |
| In a graph-based peer-helper recommender, efficacy was constrained by learners' motivation on both sides; high-performing learners risk being recommended repeatedly | Jiang, Liang & Ogata, ICCE 2024 | E2 | Add request friction reduction, nudges and a fairness cap on exposure; motivation is a product problem |
| Educational recommenders should support learner agency and be evaluated beyond accuracy | Deschênes, *IJETHE* (2020) | E2 | Show options with reasons, let the student choose; evaluate usability separately from ranking accuracy |
| Kerala UG admission is a single application with a preference-based allotment; marks and "socially determined norms" decide allotment | MGU UG CAP prospectus 2026 | E1 | The programme journey ends in an ordered preference list, not a single "apply" button |
| KEAM applicants must be 17 by 31 December of the admission year, with no relaxation | KEAM 2026 prospectus, clause 6.3.1 | E1 | Most first-year students are 17–18; DPDP child rules apply to a real share of users |
| Higher education in India is large and heterogeneous: 1,168 universities, 45,473 colleges, 4.33 crore enrolled (2021-22) | AISHE 2021-22 | E1 | Coverage claims are impossible for a small team; narrow scope is necessary |

## Users

### Primary personas (hypotheses)

**P1 — The stuck first-year ("Aiswarya", 18, BCA semester 2).**
Took BCA because of interest, not because she had programmed before. Struggles
with Data Structures. Asks classmates, but the confident ones are busy and she
does not want to appear weak. Uses WhatsApp groups that go off-topic.
*Job:* "help me get unstuck on this topic this week".
*Needs:* a specific person who recently passed the same topic, an explanation
that is not condescending, a low-embarrassment way to ask.
*Blocker:* asking is a social risk; a public "I don't understand" post is worse
than a private match.

**P2 — The capable but time-poor senior ("Rahul", 20, BCA final year).**
Good at DBMS and Python. Willing to help, but not to browse requests or commit to
a weekly schedule. Motivated by small, bounded commitments and by recognition.
*Job:* "let me help in 30 minutes without signing up for a semester of tutoring".
*Needs:* requests routed to him, time-boxed, cancellable, with a visible record
of what he helped with.
*Blocker:* open-ended obligations; being spammed after one good session.

**P3 — The Plus Two leaver ("Fathima", 17, deciding on a degree).**
Has marks and subjects but no model of what BCA, B.Sc. Computer Science and
Integrated MCA actually require or lead to. Is aware of rank lists and community
quota but not of how eligibility differs by programme.
*Job:* "tell me which programmes I can actually get into with my subjects and
marks, in an order I can defend to my parents".
*Needs:* eligibility explained, fees, distance, and a preference list she can
keep and revisit; ideally a current student she can ask.
*Blocker:* advice that turns out to be wrong; a recommendation that looks like a
guarantee.

**P4 — The PG planner ("Jithin", 21, finishing BCA, considering MCA).**
Needs to know whether his degree qualifies him, what the entrance route is, and
what a realistic next step looks like.

### Secondary users

- **Faculty or department coordinator** who could seed a cohort. Not a user of the
  recommender, but a possible distribution channel and the source of
  course-to-subject mapping. Out of MVP scope except as a data source.
- **Catalogue maintainer** (the project team) who verifies and expires records.

## Journeys

### Peer learning journey

| Step | What the student does | Failure we must prevent | Product response |
|---|---|---|---|
| 1. Notice | Realises they are stuck | Blames themselves; delays | Entry points from a subject page and from the programme page |
| 2. Declare | States subject + level + availability | Long forms; unclear "level" | 60-second onboarding, 3 fields minimum, level chosen from anchored examples |
| 3. Receive | Sees 3–5 candidates with explanations | Opaque list; nobody plausible | Reciprocal score, one-way mode, per-factor "why" |
| 4. Ask | Sends a request with an opening line | Embarrassment; no words | Prefilled, editable message; "ask a question" not "request tutoring" |
| 5. Accept/decline | The other side decides | No response; awkward rejection | Expiry, polite auto-decline, one-click accept |
| 6. Meet | Agrees a slot and mode | Scheduling ping-pong | Shared free slots shown on the card; no calendar integration in MVP |
| 7. Follow up | Says whether it helped | No feedback, so quality never improves | One-question rating after the session, feeding helper quality not popularity |

### Programme journey

| Step | What the student does | Failure we must prevent | Product response |
|---|---|---|---|
| 1. Profile | Enters stream, subjects, marks, budget, district | Marks treated as public data | Private by default; marks never shown to peers |
| 2. Filter | Sees what they are eligible for | False "eligible" on a strict rule | Three-valued verdict with reasons and missing fields |
| 3. Compare | Compares fee, distance, pathway | Fake precision | Unknown values shown as unknown, not zero |
| 4. Order | Builds a preference list | Losing work; not knowing how allotment works | Saved list with reorder, explanation of what CAP does |
| 5. Verify | Checks the official source | Stale data | Source link and retrieval date on every card |
| 6. Connect (optional) | Wants to talk to a current student | Unsafe contact | Only via accepted peer connection, never direct contact details |

## Comparison: feature priority

Priority is derived from: does the evidence show it affects the outcome (P1/P2),
and does its absence break the workflow (P0).

| Feature | Priority | Evidence | Confidence |
|---|---|---|---|
| Structured subject + level profile | P0 | Matching quality depends on it (R04 experiment) | High |
| Availability slots | P0 | Hard feasibility signal in the literature and our experiment | High |
| One-way helper search | P0 | Most users are asymmetric (R00 §6, R04) | High |
| Reciprocal study-partner list | P1 | Reciprocal mentoring improves social integration (Byl & Topping) | Medium |
| Explanation on each card | P0 | Transparency affects trust; Unibuddy ships it (E3) | Medium |
| Request/accept with expiry | P0 | Without it the loop never closes | High |
| In-app messaging after accept | P1 | Needed for the loop; risk of scope creep | Medium |
| Session rating | P1 | Feedback is the only quality signal available | Medium |
| Eligibility engine with unknown state | P0 | Wrong eligibility is the worst possible error (R06) | High |
| Preference list | P1 | Matches the actual Kerala workflow (E1) | High |
| Current-student contact on a programme | P2 | Attractive but raises safety and consent issues | Low |
| Group sessions, video, gamification | P2/Out | No evidence they are necessary; high cost | Low |

## Assumptions that need primary evidence

| # | Assumption | Why it matters | How to test |
|---|---|---|---|
| A1 | Students will disclose subject difficulty to a system, not just to friends | Without it there is no demand | 5 interviews + a fake-door screen with a "get help" button |
| A2 | Willing helpers exist in a small cohort | Matching without supply is empty | Measure helper sign-ups in a pilot; count offered subjects per cohort |
| A3 | A 60-second profile is enough for a usable match | Long onboarding kills activation | Drop-off by field; compare match quality at 3 vs 8 fields |
| A4 | Explanations increase request acceptance | Justifies the engineering cost | A/B the explanation block in a pilot |
| A5 | Students will trust a small verified catalogue over a large unverified one | Core positioning | Task test: find an eligible programme, compare confidence ratings |
| A6 | Programme recommendations create peer connections ("who else is going there") | The combination hypothesis | Instrument whether programme pages lead to peer requests |

## Proposed validation plan (not yet executed)

- **Interviews:** 5–8 students across P1–P4, 20 minutes, voluntary adults; no
  academic records collected. Questions: last time you were stuck; what you did;
  who you asked; what stopped you; how you chose your current course; what you
  wish you had known; what would make you distrust a recommendation.
- **Task test:** 5 students complete "find a programme you are eligible for" and
  "find a peer for topic X" on a paper or clickable prototype; record completion,
  errors and verbal confidence.
- **Fake-door:** a landing page describing the peer feature, measuring interest
  before building the full flow.
- **Ethics:** informed consent, no minors without guardian consent (see R11), no
  recording of academic marks in interview notes.

## Findings

1. The evidence supports peer tutoring, but modestly and conditionally; claims
   about grades must stay cautious.
2. Students arrive with asymmetric needs. A help-seeker and a helper are different
   users with different costs, and the product must serve both.
3. The programme journey ends in an ordered preference list under the Kerala CAP
   system, not in a single application.
4. Motivation and social risk, not matching quality, decide whether the loop
   completes.
5. Kerala already publishes information; our value must be personalisation,
   correctness and connection.

## Limitations

- No primary user data. Personas are constructed from literature and product
  patterns; they may be wrong in specifics.
- The Kerala-specific behaviour of students (language mixing, WhatsApp norms,
  commute patterns) is not evidenced here.
- The effect sizes cited are from published studies in other contexts, not from
  our platform.

## Recommended decisions

1. Design for **asymmetric use first**: the stuck student is the entry point, the
   helper is the supply.
2. Keep onboarding to three required fields (subject wanted, level, one
   availability slot) and make the rest optional.
3. Ship the eligibility engine before any peer social features, because wrong
   programme advice is a higher-harm error than a mediocre peer match.
4. Build the preference list, not an "apply" button.
5. Treat motivation as a product requirement: expiry, polite declines, bounded
   asks, and no public leaderboard.

## Implementation implications

- Two entry flows with a shared profile: "I need help" and "I can help".
- Ratings feed helper quality; exposure caps prevent the same five students being
  recommended to everyone (Jiang et al. report this failure).
- Instrument activation (profile completed), match request rate, acceptance rate,
  session completion and rating — these are the metrics R07 will use.

## Evidence ledger

| Source | Level | Accessed | Claim supported | Reuse |
|---|---|---|---|---|
| [Zhang et al. 2024, meta-analysis](https://link.springer.com/article/10.1007/s40299-024-00960-0) | E2 | 2026-12-29 | g = 0.480; moderators | Cite, link |
| [Topping 2015](http://www.tandfonline.com/doi/full/10.1080/02103702.2014.996407) | E2 | 2026-12-29 | Gains for tutors and tutees; modest average effects | Cite, link |
| [Byl & Topping 2023](https://doi.org/10.1016/j.stueduc.2023.101304) | E2 | 2026-12-29 | Reciprocal vs non-reciprocal integration effects | Cite, link |
| [Jiang, Liang & Ogata 2024](https://library.apsce.net/index.php/ICCE/article/view/4888) | E2 | 2026-12-29 | Motivation constraint; repeated-recommendation problem | Cite, link |
| [Deschênes 2020](https://link.springer.com/article/10.1186/s41239-020-00219-w) | E2 | 2026-12-29 | Agency; evaluate beyond accuracy | Open access |
| [MGU UG CAP prospectus 2026](https://cap.mgu.ac.in/ugcap/docs/UG_Prospectus.pdf) | E1 | 2026-12-29 | Preference-based allotment | Link, summarise |
| [KEAM 2026 prospectus](https://www.cee.kerala.gov.in/keam2026/pdf/Prospectus.pdf) | E1 | 2026-12-29 | Minimum age 17 | Link, quote |
| [AISHE 2021-22 report](https://aishe.gov.in/document/aishe-final-report-2021-22/) | E1 | 2026-12-29 | Institution and enrolment scale | Link, summarise |
| [Unibuddy social matching](https://help.unibuddy.co/en/articles/16354442-meet-your-future-uni-friends-with-social-matching-in-community) | E3 | 2026-12-29 | Existing explanation of why matched | Quote, link |
