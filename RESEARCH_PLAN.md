# Research plan — AI-Based Peer Learning and Higher Education Recommendation Platform

**Status:** Revised after critical review; research work packages R00–R14 executed,
R15–R16 defined; R17 stack and R18 website UI follow-ups researched. See the [research index](docs/research/README.md).
**Version:** 2.0 — 29 December 2026. Supersedes v1.0 (same date).
**Authority:** [CORE.md](CORE.md) and [AGENTS.md](AGENTS.md).
**Review record:** [docs/research/R00-plan-review.md](docs/research/R00-plan-review.md).

## 1. What we are investigating

Two recommendation problems that a shared student profile may connect:

- **People-to-people:** which peer can help this student, and which student can
  this peer usefully help, given subject, level, availability, language and
  preferences.
- **People-to-programme:** which higher-education programmes and institutions a
  student is *eligible* for, and which of those best match their preferences.

The second is gated by official eligibility rules; the first is gated by mutual
willingness and feasibility. Neither is novel alone. The research asks whether a
combined, explainable, Kerala-focused tool is useful and buildable by a BCA
final-year student — not whether it is unique.

## 2. What changed from v1.0, and why

| # | Problem in v1.0 | Change | Evidence |
|---|---|---|---|
| 1 | No decision rule | Added §10 decision rubric | R00 §1 |
| 2 | Core claim at P2 | R13 promoted to P1 | R00 §2 |
| 3 | Eligibility treated as a filter | Three-valued rule engine, all-of/any-of/marks/exam schemas | R00 §3, R06 |
| 4 | Kerala CAP workflow absent | Programme ≠ institution; preference-list UI | R00 §4, R05 §4 |
| 5 | Cold start only as an algorithm property | Cold start both directions + R15 liquidity | R00 §5, R04 |
| 6 | Reciprocity assumed to help | Soft reciprocal score + one-way modes; strict exchange tested and rejected | R00 §6, R04 |
| 7 | Data maintenance unbudgeted | R16 capacity cap | R00 §7, R05 §7 |
| 8 | Privacy scheduled late | Registration-age decision at P0 | R00 §8, R11 |
| 9 | Undefined evidence levels | E1–E5 scale in §9 | R00 §9 |
| 10 | Work that could not change a decision | Recommenders library rejected; R08/R09 merged; R02 fallback | R00 §10 |

## 3. Research questions and status

P0 = blocks architecture or scope; P1 = blocks the related feature; P2 = only if
evidence justifies it.

| ID | Priority | Question | Status | Output |
|---|---|---|---|---|
| R00 | P0 | Is the plan itself sound? | Done | [R00](docs/research/R00-plan-review.md) |
| R01 | P0 | What existing software covers these two modules, including Kerala/India and combined products? | Done | [R01](docs/research/R01-software-landscape.md) |
| R02 | P1 | Who are the users, what do they need, when would they use both modules? | Done (literature and product evidence; no primary interviews) | [R02](docs/research/R02-users-and-workflows.md) |
| R03 | P0 | What constitutes useful peer compatibility, and how is the profile represented? | Done | [R03](docs/research/R03-peer-compatibility.md) |
| R04 | P0 | Which algorithm finds useful peers with little data? | Done, with experiment | [R04](docs/research/R04-peer-matching.md) |
| R05 | P0 | Can we obtain trustworthy college, programme and eligibility data? | Done | [R05](docs/research/R05-education-data.md) |
| R06 | P0 | Which higher-education recommendation is valid and explainable? | Done, with experiment | [R06](docs/research/R06-college-recommendation.md) |
| R07 | P0 | How do we measure effectiveness without misleading claims? | Done | [R07](docs/research/R07-evaluation.md) |
| R08 | P1 | Which collaboration features are needed after matching? | Done | [R08](docs/research/R08-collaboration-features.md) |
| R09 | P1 | How do we make recommendations understandable and usable? | Done | [R09](docs/research/R09-explainability-and-ux.md) |
| R10 | P1 | What is the simplest viable architecture and stack? | Done | [R10](docs/research/R10-architecture-and-stack.md) |
| R11 | P0/P1 | How are safety, privacy, integrity and fairness handled? | Done (not legal advice) | [R11](docs/research/R11-security-privacy-safety.md) |
| R12 | P1 | How is the catalogue maintained and verified? | Done | [R12](docs/research/R12-catalogue-maintenance.md) |
| R13 | P1 | Is the combination better than separate tools? | Done as a scoped hypothesis with a test plan | [R13](docs/research/R13-differentiation-and-feasibility.md) |
| R14 | P2 | Is advanced ML justified? | Done: no, not now | [R14](docs/research/R14-advanced-ml.md) |
| **R15** | P1 | Can an empty or small cohort produce useful matches (liquidity)? | Defined, not yet measured with real users | §6, R04 §7, R13 |
| **R16** | P1 | How many programme records can the team verify and keep current? | Estimated from R05/R12 evidence | R05 §7, R12 |
| **R17** | P1 | Which stack best supports Stitch-first web design and managed PostgreSQL/auth? | Documented recommendation pending owner approval | [R17](docs/research/R17-tech-stack-stitch-supabase.md) |
| **R18** | P1 | Which pages, controls, and responsive layouts suit the website's actual workflows? | Researched; screen proposals pending design approval | [R18](docs/research/R18-website-ui-and-screen-inventory.md) |

## 4. Method

1. **Repository first.** Read CORE, AGENTS, the previous plan, all research
   studies and Git history before any search (AGENTS.md requirement).
2. **Software before models.** GitHub repositories were read at file level
   (models, routes, scoring code), not judged from README claims. Product pages
   were read for capability, then labelled vendor-reported.
3. **Official sources for rules and data.** Statutes, prospectuses, government
   dashboards and ranking frameworks are cited with the exact text relied on.
4. **Separate the two problems.** Peer compatibility and programme eligibility
   have different evaluation logic and were not merged into one score.
5. **Experiment before recommending.** Two reproducible experiments
   ([experiments/](experiments/)) compare baselines and test the rule engine.
6. **Record rejections.** Each rejected option and its reason is in the
   [decision log](docs/research/DECISION-LOG.md).
7. **State what is not known.** Every study has a limitations section, and
   synthetic results are labelled as such.

### Search protocol

Queries were run against GitHub code/repository search, general web search,
publisher pages and official portals. Representative queries: `study partner
matching students`, `skill swap student platform`, `reciprocal recommendation`,
`peer tutoring recommendation`, `college recommendation India`, `KEAM
prospectus`, `MGU CAP prospectus`, `AISHE university list`, `NIRF methodology`,
`DPDP Rules 2025`. Inclusion: directly relevant to peer matching, educational
recommendation, eligibility, data or architecture. Exclusion: unrelated social
matching, course-content platforms, repositories with no readable logic, and
claims that could not be checked. Search dates: 2026-12-29.

## 5. Data and ethics constraints

- No real student data is used. The cohort is synthetic and seeded; the
  programme catalogue is illustrative except for transcribed eligibility rules.
- Personal data collection is minimised by design (R11).
- Published benchmarks are never presented as project results; the two
  experiments are labelled synthetic/illustrative in every table.

## 6. Proposed MVP boundary (research-backed)

**In scope**

1. Student profile: subjects taught and wanted (with level), availability slots,
   language, mode, year, institution — all editable.
2. Peer discovery: one-way helper search **and** reciprocal "study partner"
   list, each with a why-this-match explanation and a request/accept flow.
3. Programme discovery: a deliberately small, source-cited catalogue
   (programme + institution + eligibility rule + provenance), eligibility
   filtering with three-valued output, preference ranking, and a preference
   list the student can save.
4. Basic messaging inside an accepted connection, with block/report.
5. Admin-side catalogue maintenance: add, verify, expire a record.

**Out of scope for now:** admission-chance prediction, live video, AI tutoring,
mentor marketplace, payments, nationwide catalogue, group sessions, mobile apps,
advanced ML ranking, social feed.

**Kerala/MGU focus** is adopted as a scope decision (not a claim of generality)
because the eligibility rules, admission workflow and data sources could be
verified there within the project window.

## 7. Milestones and gates

| Stage | Work | Gate to pass |
|---|---|---|
| A — Evidence | R00–R01, R05 first pass | Can name the closest alternatives and the exact data we may reuse |
| B — Feasibility | R03, R04, R06, R07 | Baseline algorithms reproduce; rule engine passes a golden set; catalogue sample verified |
| C — Product | R08–R12, R16 | MVP workflow, schema, privacy posture and maintenance plan agreed |
| D — Validation | R13, R15 with real users | Activation and match-acceptance measured on a small pilot, reported honestly |

## 8. Artefacts produced

- Studies in [docs/research/](docs/research/README.md), one per work package.
- Experiments in [experiments/](experiments/) with unit tests and result files.
- [Decision log](docs/research/DECISION-LOG.md), [source registry](docs/research/SOURCES.md),
  [MVP and roadmap](docs/research/MVP-AND-ROADMAP.md).

## 9. Evidence grading

| Level | Meaning | Example |
|---|---|---|
| E1 | Official primary: statute, government portal, prospectus, official documentation | KEAM 2026 prospectus; DPDP Act |
| E2 | Peer-reviewed research | Potts et al. 2018; Palomares et al. 2021 |
| E3 | Vendor or help-centre documentation, unverified by testing | Unibuddy help article; Shiksha page |
| E4 | Source-code inspection of a repository at a named commit/tree | Study-Buddy matching code; Avanti data builders |
| E5 | Opinion, forum post, or inference by this project | Our design judgements |

Claims graded E5 are labelled "proposal" or "assumption" in the text. Vendor
claims are never upgraded to E1 by repetition.

## 10. Decision rubric

When options are compared, they are scored on:

1. **Evidence strength** — does an E1/E2 source or our own measurement support it?
2. **Coverage / usefulness** — how many students get a usable result?
3. **Explainability** — can we say why, in a sentence a student understands?
4. **Build and maintenance cost** — developer-weeks plus ongoing data effort.
5. **Risk** — privacy, wrong eligibility, abuse, dependency lock-in.

Tie-breaker order: (a) fewer moving parts, (b) fewer new dependencies,
(c) reversible choice, (d) reversible later with data migration.

A decision that fails criterion 3 or 5 is rejected even if it wins on
coverage. This is why no black-box model is in the MVP.

## 11. Completion criteria

The research phase is complete when:

- the closest alternatives are named with evidence, and the differentiation
  statement makes no unsupported novelty claim ([R01](docs/research/R01-software-landscape.md), [R13](docs/research/R13-differentiation-and-feasibility.md));
- a peer-matching baseline is implemented, measured and explained ([R04](docs/research/R04-peer-matching.md));
- an eligibility-aware programme ranking exists with a golden-set accuracy
  result and zero ineligible items in recommended output ([R06](docs/research/R06-college-recommendation.md));
- the data that can legally and practically be maintained is identified, with a
  capacity limit ([R05](docs/research/R05-education-data.md), [R12](docs/research/R12-catalogue-maintenance.md));
- architecture, stack, evaluation and safety positions are documented
  ([R07](docs/research/R07-evaluation.md), [R10](docs/research/R10-architecture-and-stack.md), [R11](docs/research/R11-security-privacy-safety.md));
- remaining uncertainties are listed with a plan to test them
  ([MVP-AND-ROADMAP](docs/research/MVP-AND-ROADMAP.md)).
