# R00 — Review of the research plan, and what changed

**Status:** Complete. This study records how [RESEARCH_PLAN.md](../../RESEARCH_PLAN.md)
was criticised and revised before the research was executed.
**Date:** 29 December 2026.

## Executive summary

The original plan was unusually careful for a student project: it separated
software evidence from marketing claims, refused to assume novelty, and put
gates before architecture. It still had eight weaknesses that shaped the work
that followed:

1. No decision rule. "Choose the least complex option" is not testable without
   criteria, weights or tie-breakers.
2. The central claim was under-prioritised. The value of *combining* peer
   matching with higher-education guidance was parked at P2, although it is the
   project's reason to exist.
3. Eligibility was treated as a simple filter. The Kerala sources show
   multi-clause rules (stream, subject sets, minimum marks, entrance exam,
   nativity, reservation) that a flat filter cannot express.
4. The Kerala admission workflow was missing. Undergraduate admission under
   Mahatma Gandhi University runs through a single Centralised Allotment Process
   (CAP) with a *preference list*, which changes what "recommend a college"
   means.
5. The cold-start problem was treated as an algorithm property. In a reciprocal
   system it is also a supply problem: a new user who offers nothing can be
   matched *to* helpers but will never appear in anyone else's list.
6. Data maintenance was assumed rather than budgeted. Nobody asked how many
   programme records one student can verify and keep current.
7. Privacy was scheduled late, although the DPDP Act's children provisions
   determine whether school-age students may register at all.
8. There was no evidence grading scale, so "verified" and "vendor says so" could
   drift into the same table.

Each point produced a concrete change, summarised in section 10 and in the plan (see §2 there).

## Research objectives of this review

- Test the plan against the repository's own rules in [AGENTS.md](../../AGENTS.md).
- Identify missing questions that would invalidate an architecture decision if
  left unanswered.
- Remove work that cannot change a decision.
- Produce a plan whose completion can be checked.

## Method

1. Read [CORE.md](../../CORE.md), [AGENTS.md](../../AGENTS.md) and the plan in full.
2. Checked the repository and Git history for prior research (none; five commits,
   all documents).
3. Walked each work package and asked: *what decision would this change, and
   what would we do differently depending on the answer?* Packages that could
   not answer that question were merged or demoted.
4. Cross-checked the plan's data assumptions against the official sources it
   cites (Section 3 of [R05](R05-education-data.md)).
5. Ran two small experiments (R04, R06) to test whether the plan's algorithmic
   questions were the right ones. Both changed the plan: see section 4.

## Existing software and implementations consulted

This review was informed by the landscape work that became [R01](R01-software-landscape.md).
The software that most influenced the revision is summarised below; each was read at
file level (E4) or on its official page (E3/E1).

| Software | Evidence | What it showed | Effect on the plan |
|---|---|---|---|
| [Unibuddy social matching](https://help.unibuddy.co/en/articles/16354442-meet-your-future-uni-friends-with-social-matching-in-community) | E3 | Peer connection around study choices already exists, one-way | The combination claim became "testable", not "novel" |
| [Career Prayanam](https://careerprayanam.education.kerala.gov.in/) | E1 | Kerala already publishes courses, institutions, fees and eligibility | College-discovery scope narrowed to personalisation and eligibility |
| [Avanti college-predictor](https://github.com/avantifellows/college-predictor) | E4 | Cut-off prediction and its data hazards | Confirmed eligibility must be separated from prediction |
| [skill_swap](https://github.com/sahilppatel1807/skill_swap) | E4 | A complete request/connection state machine at student scale | The collaboration package became concrete and bounded |
| [Study-Buddy](https://github.com/Padasdaf/Study-Buddy), [StudyBuddyMatchingWithAI](https://github.com/ASHRITHAPENKE/StudyBuddyMatchingWithAI) | E4 | Weak matching features and an explainable weighted score | Explainability became a plan requirement |

## Findings

### 1. The plan has no decision rule

The plan asks for "the least complex option that provides measurable value",
but never defines measurable value, who judges it, or how ties break. Two
researchers could reach opposite conclusions and both claim compliance.

**Change:** added a decision rubric (RESEARCH_PLAN.md §10) with five criteria and a
tie-breaker order.

### 2. The combined-value question was parked too late

R13 ("Is the combination genuinely better than separate tools?") was P2. If the
answer is no, the product is two mediocre standalone tools. Evidence found
during the work makes the risk concrete: Unibuddy already offers social matching
inside university communities, and Kerala's own Career Prayanam already covers
courses, institutions, fees, eligibility and admission routes. A combined tool
must justify itself against both.

**Change:** R13 promoted to P1 and reframed around a measurable claim
(shared profile saves onboarding work; a recommended programme creates a
legitimate reason to meet peers on that course). Still not a novelty claim.

### 3. Eligibility is not a filter

Official text shows conjunctive rules. The MGU BCA (Honours) rule is a
disjunction over about nine acceptable optional subjects. The KEAM B.Tech route
requires Mathematics, Physics *and* Chemistry, plus an entrance rank. A flat
"one of these subjects" filter marks a Biology student eligible for B.Tech — the
first version of our own experiment did exactly that until the rule schema was
extended with an "all of" condition (documented in [R06](R06-college-recommendation.md)).

**Change:** eligibility schema must express *all-of*, *any-of*, minimum marks,
entrance exam, qualification level (Plus Two vs degree) and reserved-category
rules. Added an explicit three-valued verdict design.

### 4. The Kerala admission workflow was missing from the plan

MGU's UG CAP prospectus describes one online application, a preference list and
allotment by options plus academic performance plus "socially determined norms".
The student's task is therefore *ordering programmes*, not *applying to a
college*. Our UI and data model must support a preference list, and "college"
and "programme" must be separate entities (one college offers many programmes;
one programme runs in many colleges).

**Change:** data model and UI requirements in [R05](R05-education-data.md),
[R06](R06-college-recommendation.md) and [R09](R09-explainability-and-ux.md).

### 5. Cold start is a supply problem too

The original R04 lists cold start as an algorithm property. In a people-to-people
system, a new user with no teach offer is *invisible* to everyone else. Our
experiment measured this: at 1,000 students no new profile appeared in anyone's
top-5 under a plain reciprocal score; at 300 students 29% appeared, but only as
epsilon-tied near-zero scores filling empty slots. Reserving one exploration slot
raised visibility to 42% at 300 users (cost about 1 point of mutual acceptance)
but only to 5% at 1,000, because 129 new users competed for one slot per query.

**Change:** R04 now covers cold-start *both* directions; R13 includes a
liquidity/seed strategy; a new work package R15 was added for cohort liquidity.

### 6. Strict reciprocity is not automatically better

Both the plan and the literature frame peer matching as reciprocal. In practice
most students are asymmetric: someone wants help and offers nothing yet. Our
experiment found that a *strict* mutual-exchange filter (each side must teach
something the other wants) cut coverage to 54% of the cohort and reduced mutual
acceptance versus a soft reciprocal score (0.201 vs 0.269 at 1,000 users).
Potts et al. can afford hard constraints because RiPPLE runs inside a course with
declared topics and availability; a cohort-wide platform cannot.

**Change:** the recommended design is a soft reciprocal score plus explicit
one-way modes ("find a helper", "help someone"), with hard filters reserved for
true infeasibility (blocking, incompatible time zone). This is a scope revision,
recorded in [R03](R03-peer-compatibility.md) and [R04](R04-peer-matching.md).

### 7. Data maintenance was not budgeted

R05 and R12 ask for verified data but never for a cost. Manual verification at
roughly 5–10 minutes per programme record means 100 programmes is 8–17 hours for
the first pass, before any refresh. That is a real share of a final-year project.

**Change:** added R16 (data operations capacity) and a hard cap on catalogue
size in the MVP scope, expressed as records that can be re-verified within one
semester.

### 8. Privacy timing

The DPDP Act, 2023 defines a child as anyone under 18 and requires verifiable
parental consent before processing a child's personal data (Section 9). Most
first-year undergraduate students in Kerala are 17–18. The decision "who may
register" therefore precedes UI design.

**Change:** R11 raised to P0 for the registration-age decision, while the full
threat model stays P1.

### 9. Missing evidence grading

The plan asked for "verification level" without defining levels.

**Change:** added a five-level evidence scale (RESEARCH_PLAN.md §9), used in every
evidence ledger.

### 10. Work that cannot change a decision was removed or merged

| Original item | Action | Reason |
|---|---|---|
| Adopt the Recommenders library | Rejected for MVP | Adds PyTorch-scale dependencies; our baselines are a few hundred lines and we need explainability, not deep models. MIT licence makes it available later. |
| R07 "blinded or independent relevance judgments" | Kept, but staged | Full blinded judging is out of reach without a user panel; a golden set plus synthetic sensitivity analysis plus a small pilot is the realistic ladder. |
| R09 separate UI study | Merged with R08 | Both are about the post-match flow; splitting produced two thin documents. |
| R10 architecture comparison | Narrowed | Kept, but only options that a single developer can deploy and maintain. |
| R02 interviews | Demoted to P1 with a documented fallback | Access to students is uncertain. Fallback: structured task walkthroughs with 3–5 peers plus literature-based persona evidence. |

## Comparison: original vs revised plan

| Dimension | Original | Revised |
|---|---|---|
| Decision making | "least complex" | five criteria, explicit tie-breaker |
| Core claim | P2 | P1, measurable |
| Eligibility | filter | three-valued rule engine with all/any/marks/exam/level |
| Kerala workflow | absent | CAP preference-list model |
| Cold start | one direction | both directions + liquidity work package |
| Reciprocity | assumed beneficial | recommended as soft score, tested |
| Data cost | absent | capacity cap in MVP |
| Privacy | P1 late | registration-age decision P0 |
| Evidence | undefined levels | E1–E5 rubric |
| Evaluation | aspirational | staged ladder with defined samples |

## Limitations of this review

- It is a single reviewer's judgement, not a panel.
- No student interviews were conducted, so user-need priorities remain
  literature- and product-derived (R02).
- The experiments use synthetic and illustrative data; they test algorithm
  behaviour, not learning outcomes.

## Recommended decisions

1. Adopt the revised plan and the evidence rubric.
2. Treat "eligible / ineligible / unknown" as a first-class part of the product,
   not a validation detail.
3. Design for asymmetric use from day one.
4. Keep the catalogue deliberately small and re-verifiable.

## Implementation implications

- Rule engine and eligibility schema are on the critical path (before UI).
- The peer module needs a one-way path and an exposure policy in the first
  release, not later.
- The recommendation module must render provenance (source, date, verified flag)
  on every card.

## Evidence ledger

| Source | Type | Accessed | Claim supported | Reuse |
|---|---|---|---|---|
| [CORE.md](../../CORE.md) | Repository primary | 2026-12-29 | Approved scope | Project |
| [AGENTS.md](../../AGENTS.md) | Repository primary | 2026-12-29 | Research and evidence rules | Project |
| [RESEARCH_PLAN.md](../../RESEARCH_PLAN.md) | Repository primary | 2026-12-29 | Original plan text quoted above | Project |
| [MGU UG CAP prospectus 2026](https://cap.mgu.ac.in/ugcap/docs/UG_Prospectus.pdf) | Official primary (E1) | 2026-12-29 | CAP single application, preference-based allotment, BCA subject rule | Link, summarise |
| [KEAM 2026 prospectus](https://www.cee.kerala.gov.in/keam2026/pdf/Prospectus.pdf) | Official primary (E1) | 2026-12-29 | Engineering eligibility and rank requirement | Link, summarise |
| [DPDP Act 2023, s.9](https://egazette.gov.in/WriteReadData/2023/248045.pdf) | Statute (E1) | 2026-12-29 | Child = under 18; verifiable parental consent | Link, quote |
| See [R04](R04-peer-matching.md) and [R06](R06-college-recommendation.md) | Own experiments | 2026-12-29 | Coverage and constraint findings | Project |
