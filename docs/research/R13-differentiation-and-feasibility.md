# R13 — Differentiation, feasibility and the combination hypothesis

**Status:** Complete as an evidenced position with a test plan. **Date:** 29 December 2026.

## Executive summary

**There is no novelty claim to make.** Peer tutoring exists (Knack,
Schoolhouse.world), study-community matching exists (Unibuddy), college discovery
exists (Shiksha, Careers360), and Kerala already has a government portal covering
careers, courses, institutions, fees and eligibility (Career Prayanam). A report
that claims to be the first to combine these would be false and easy to disprove.

What can be defended is narrower and testable:

> A Kerala-focused tool that checks a student's eligibility against quoted official
> programme rules (including "we do not know"), turns the result into an ordered
> preference list matching the state's centralised admission process, and connects
> the student to peers for the subjects that programme actually requires — with an
> explanation on every card and no admission-chance prediction.

The **combination hypothesis** — that one shared profile makes the two modules
better than two separate tools — is not yet proven. It has two concrete
mechanisms, each of which can be measured:

- **H1 (effort):** a student who has already entered stream, subjects and marks for
  the programme module does not re-enter them for peer matching, and vice versa.
- **H2 (relevance):** a recommended programme creates a legitimate reason to meet
  peers ("who else is starting BCA here?"), producing peer requests that a generic
  study-buddy tool would not produce.

If neither holds in a pilot, the honest conclusion is to keep the two modules
separate or drop one.

## Research objectives

1. State the closest alternatives accurately.
2. Define a differentiation claim that survives checking.
3. Assess feasibility for a BCA final-year project.
4. Define how to test the combination hypothesis and what would falsify it.

## Closest alternatives

| Alternative | What it covers | What it does not | Distance from us |
|---|---|---|---|
| [Career Prayanam](https://careerprayanam.education.kerala.gov.in/) (Kerala Govt) | Careers, courses, institutions, fees, eligibility, admission routes, scholarships; daily updates; no login | Personalised eligibility verdict; preference list; peer connection | **Closest on information.** We must not rebuild it |
| [Unibuddy](https://unibuddy.com/discover/) | Prospective students discover institutions; social matching inside university communities | Academic teach/learn matching; eligibility rules; Kerala programme data | Closest on peer connection; one-way and social |
| [Knack](https://www.joinknack.com/students) | Course-specific peer tutoring paid by the institution | Programme choice; eligibility; India | Closest on tutoring quality model |
| [Schoolhouse.world](https://schoolhouse.world/faq/en/article/what-is-peer-tutoring-on-schoolhouseworld-1chutdl) | Free small-group peer tutoring with tutor certification | Local programme data; reciprocal matching | Adjacent |
| [Shiksha](https://www.shiksha.com/college-admission-counselling) / [Careers360](https://university.careers360.com/college-predictor) | Large college catalogues, score-based shortlists, exam predictors | Kerala rule-level eligibility; peers | Data-volume competitors we cannot match |
| [Avanti college-predictor](https://github.com/avantifellows/college-predictor) | Cut-off lookup for many entrance exams, open source | Peer learning; MGU-style eligibility rules | Methodological reference |

## Existing software and implementations

The differentiation argument only holds against a precise picture of what exists.
This table is the comparison the claim depends on.

| Implementation | Strength we cannot beat | Gap we can fill | Evidence |
|---|---|---|---|
| [Career Prayanam](https://careerprayanam.education.kerala.gov.in/) | Government data, daily updates, state-wide coverage | Personal eligibility verdict, preference list, peer link | E1 |
| [Unibuddy](https://help.unibuddy.co/en/articles/16354442-meet-your-future-uni-friends-with-social-matching-in-community) | Institutional distribution, social matching at scale | Academic teach/learn matching, Kerala programme rules | E3 |
| [Knack](https://www.joinknack.com/students) | Paid tutoring supply, course-level tutors | Free reciprocal exchange, programme-choice integration | E3 |
| [Shiksha](https://www.shiksha.com/college-admission-counselling) / [Careers360](https://university.careers360.com/college-predictor) | Catalogue volume, counselling staff | Rule-level correctness we can audit and show | E3 |
| [Avanti college-predictor](https://github.com/avantifellows/college-predictor) | Breadth of entrance exams | MGU-style eligibility plus peer learning | E4 |

## The differentiation statement, and what each part rests on

| Claim | Evidence it rests on | What would falsify it |
|---|---|---|
| Eligibility is checked against quoted official rules, not estimated | R05/R06: rules transcribed from prospectuses; 96/96 golden-set result | A source showing our rule encoding diverges from the prospectus |
| "Unknown" is a first-class answer | R06: 7 of 8 programmes return unknown for an empty profile | Students finding unknown states useless in testing |
| No admission-chance prediction | R06: no official MGU UG cut-off data found | Discovery of an official, multi-year, programme-level cut-off dataset |
| Peer matching is academic and directional | R03/R04: teach/learn per subject; reciprocal score validated on a benchmark | A product doing the same for Kerala institutions |
| Explanations are traceable to score components | R04/R09: explanations rendered from components, not generated | Usability test showing explanations confuse rather than help |
| Kerala-focused | R05: MGU and KEAM sources verified in detail | A broader dataset we can legally and practically maintain |

None of these claims requires the word "first" or "unique".

## Feasibility

### Skills and effort

| Area | Skill needed | Difficulty for a BCA student | Mitigation |
|---|---|---|---|
| FastAPI + Jinja pages | Python web basics | Medium | Small number of routes; reuse patterns |
| PostgreSQL + migrations | SQL, Alembic | Medium | Start with SQLite locally, same SQL |
| Rule engine | Careful data modelling | Medium | Golden set already written |
| Peer scorer | Basic set maths and weighted sums | Low–medium | Reference implementation exists |
| Sessions and authorisation | Web security basics | Medium | One helper, tests |
| Admin catalogue | CRUD plus validation | Low | Minimal screens |
| Testing | Unit tests | Low | Existing suites in `experiments/` |

### Time

| Milestone | Estimated effort |
|---|---|
| Profile, auth, availability | 2 weeks |
| Peer discovery + explanations | 2 weeks |
| Request/accept/message flow | 2 weeks |
| Programme catalogue schema + admin | 2 weeks |
| Eligibility engine + preference list | 2 weeks |
| Catalogue transcription (100 records) | 2–3 weeks part-time |
| Testing, accessibility, report | 2 weeks |

Roughly 12–15 weeks part-time. The catalogue is the item most likely to overrun,
which is why R12 imposes a cap.

### Cost

- Hosting: a PaaS web service plus managed Postgres on free or low tiers; exact
  terms change, so verify at deployment.
- No paid APIs, no GPU, no SMS, no email provider required for the MVP (invites can
  be in-app).
- Domain: optional.

### Data volume

100–150 programme offerings from one university plus one entrance route. This is
enough to demonstrate eligibility logic and preference ranking without pretending
to cover India.

## R15 — Liquidity: will a small cohort produce matches?

The simulation in R04 gives a first estimate: with 300 synthetic students spread
over 28 subjects (about 11 per subject), 83% of students appeared in someone's
top-5 and mutual acceptance of the top-5 was about 2.8× the base rate; at 1,000
students (about 36 per subject) coverage was 76% and the lift 3.1×. Coverage fell
sharply when strict constraints were added. That suggests a rule of thumb of
**roughly 10 active users per subject cluster**, which is a hypothesis, not a
requirement.

Practical implications:

| Problem | Response |
|---|---|
| A new cohort has no teaching offers | One-way helper mode; onboarding asks "what could you help someone with?" early |
| New users never appear in others' lists | Exposure quota or invitation flow (measured in R04: one fixed slot did not scale) |
| A department is too small | Scope the pilot to one programme cohort with shared courses, where overlap is high |
| Popular helpers are over-requested | Weekly request cap and exposure cap |
| No matches at all | Show "no match yet" plus a subject-level request board as a fallback |

Liquidity is the most under-estimated risk in the project. It is a product and
recruitment problem, not an algorithm problem, and it must be measured in the
pilot rather than assumed.

## Risks

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Empty-cohort cold start | High | High | One-department pilot; one-way mode; exposure policy |
| Catalogue out of date | Medium | High | Academic-year stamping; expiry; hash checks |
| Scope creep into prediction or groups | High | Medium | Documented non-goals; rubric rejects unexplainable features |
| Data entry eats the timeline | Medium | High | 100–150 cap; transcription templates |
| Harassment incident | Medium | High | Block/report/rate limits; 18+ policy |
| Wrong eligibility verdict | Low (with tests) | Very high | Golden set in CI; verbatim rule; "not a guarantee" |
| One developer unavailable | Medium | High | Keep modules small; document decisions in the repository |
| Privacy non-compliance | Low–medium | High | Data minimisation; 18+; DPDP-aligned notices |

## How to test the combination hypothesis

| Test | Measure | Pass condition (proposed) |
|---|---|---|
| H1 effort | Share of users who reach peer matching after using the programme module, and time to first request | Median time to first request under 3 minutes; no repeated entry of marks |
| H2 relevance | Share of peer requests originating from a programme page | ≥ 15% of requests in the pilot |
| Overall value | Task success on both journeys; stated preference for one tool vs two | ≥ 4 of 5 users complete both tasks unaided |

These thresholds are proposals ([E5]) and should be revised after the first
usability test.

## Findings

1. The honest differentiation is *depth in one state's rules plus peer connection*,
   not a new category.
2. Career Prayanam is the closest information competitor; Unibuddy is the closest
   peer-connection competitor. Neither does the other's job.
3. The project is feasible in one semester if, and only if, the catalogue is capped
   and prediction is excluded.
4. Liquidity, not ranking quality, is the main product risk.
5. The combination hypothesis is testable with two measurements and should be
   tested before any further feature work.

## Limitations

- Effort estimates are the author's judgement, not measured.
- No pilot has been run, so liquidity remains a hypothesis.
- The differentiation statement has not been tested with students; they may not care
  about the distinction that we think matters.

## Recommended decisions

1. Use the differentiation statement above, verbatim, in the report, with the word
   "first" absent.
2. Adopt the 12–15 week plan and the 100–150 record cap.
3. Prioritise liquidity measures over additional features.
4. Test H1 and H2 in the first pilot and report the result whatever it is.
5. Keep the documented non-goals visible to prevent scope creep.

## Implementation implications

- Programme pages need a "find peers for this programme" entry point from day one,
  or H2 cannot be measured.
- Instrument time-to-first-request and request origin.
- Recruit one cohort, not "all students", for the pilot.

## Evidence ledger

| Source | Level | Accessed | Claim supported | Reuse |
|---|---|---|---|---|
| [Career Prayanam](https://careerprayanam.education.kerala.gov.in/) | E1 | 2026-12-29 | Kerala information coverage | Link only |
| [The Hindu, 29 Oct 2025](https://www.thehindu.com/news/national/kerala/minister-opens-online-career-guidance-portal/article70217296.ece) | E1 | 2026-12-29 | Portal scope at launch | Quote |
| [Unibuddy Discover](https://unibuddy.com/discover/) | E3 | 2026-12-29 | Institution discovery plus student connection | Link |
| [Knack](https://www.joinknack.com/students) | E3 | 2026-12-29 | Peer tutoring model | Quote |
| [Shiksha](https://www.shiksha.com/college-admission-counselling) | E3 | 2026-12-29 | Catalogue scale | Quote |
| [R04](R04-peer-matching.md) | E5 (own) | 2026-12-29 | Coverage and exposure measurements | Project |
