# Research index — AI-Based Peer Learning and Higher Education Recommendation Platform

**Last updated:** 29 December 2026.
**Authority:** [CORE.md](../../CORE.md), [AGENTS.md](../../AGENTS.md),
[RESEARCH_PLAN.md](../../RESEARCH_PLAN.md) (v2, revised after review).

This folder holds the initial research phase, follow-up studies, two reproducible experiments, a central source registry, a decision log and a proposed MVP definition.

## Start here

| If you want to know… | Read |
|---|---|
| What already exists and why our claim is narrow | [R01](R01-software-landscape.md), [R13](R13-differentiation-and-feasibility.md) |
| How peer matching works and why this algorithm | [R03](R03-peer-compatibility.md), [R04](R04-peer-matching.md) |
| Whether eligibility data is obtainable and what it costs | [R05](R05-education-data.md), [R12](R12-catalogue-maintenance.md) |
| How programme recommendation avoids wrong answers | [R06](R06-college-recommendation.md) |
| How any of it will be evaluated honestly | [R07](R07-evaluation.md) |
| What to build, in what order, with what stack | [MVP-AND-ROADMAP](MVP-AND-ROADMAP.md), [R10](R10-architecture-and-stack.md), [R17 — Stitch/Supabase follow-up](R17-tech-stack-stitch-supabase.md) |
| What pages, controls and layouts the website needs | [R18](R18-website-ui-and-screen-inventory.md), [screen index](R18-website-ui-and-screen-inventory.md#screen-index), [DESIGN.md](../../DESIGN.md) |
| Why each technical choice was made and what was rejected | [DECISION-LOG](DECISION-LOG.md) |
| Where every fact came from | [SOURCES](SOURCES.md) |

## Studies

| ID | Study | Status | One-line finding |
|---|---|---|---|
| R00 | [Plan review](R00-plan-review.md) | Complete | Ten weaknesses fixed; decision rubric and evidence scale added; core claim promoted |
| R01 | [Software landscape](R01-software-landscape.md) | Complete | Both modules and their overlap exist; closest repos have no licence or are GPL-3.0; reuse patterns, not code |
| R02 | [Users and workflows](R02-users-and-workflows.md) | Complete (no interviews) | Peer tutoring has a moderate effect (g = 0.48); motivation and asymmetry, not matching, are the constraints |
| R03 | [Peer compatibility](R03-peer-compatibility.md) | Complete | Intent per subject, level gap and availability; gender/marks/personality excluded |
| R04 | [Peer matching](R04-peer-matching.md) | Complete + experiment | Soft reciprocal score wins (0.269 vs base 0.086); strict mutual exchange loses coverage |
| R05 | [Education data](R05-education-data.md) | Complete (first pass) | No official programme-level eligibility dataset; annual prospectuses are the source; 100–150 records is the affordable cap |
| R06 | [Programme recommendation](R06-college-recommendation.md) | Complete + experiment | Three-valued eligibility, 96/96 golden set; eligibility-blind baseline violates constraints in 28.3% of top-5 slots |
| R07 | [Evaluation](R07-evaluation.md) | Protocol | Three separate evaluations; staged label ladder; sample sizes and leakage controls |
| R08 | [Collaboration features](R08-collaboration-features.md) | Design | Small state machine plus text messaging; no real-time, no groups, no files |
| R09 | [Explainability and UX](R09-explainability-and-ux.md) | Design | Reasons rendered from score components; unknown and empty states designed first |
| R10 | [Architecture and stack](R10-architecture-and-stack.md) | Recommendation | FastAPI + Jinja2 + PostgreSQL; no SPA, no vector DB, no microservices |
| R11 | [Security, privacy, safety](R11-security-privacy-safety.md) | Design (not legal advice) | DPDP makes under-18 users a consent problem; MVP is 18+ with minimised data |
| R12 | [Catalogue maintenance](R12-catalogue-maintenance.md) | Process + R16 | Six-step workflow with provenance and expiry; 13–22 h for 100 records |
| R13 | [Differentiation and feasibility](R13-differentiation-and-feasibility.md) | Position + test plan | No novelty claim; depth in Kerala rules plus peer connection; liquidity is the top risk |
| R14 | [Advanced ML](R14-advanced-ml.md) | Decision | No advanced ML now; explicit triggers and a cheap upgrade order |
| R15 | Liquidity (in [R13 §R15](R13-differentiation-and-feasibility.md)) | Hypothesis | ~8–10 active users per subject cluster may be enough; unproven |
| R16 | Data capacity (in [R12 §R16](R12-catalogue-maintenance.md)) | Estimate | 100–150 records, 13–22 h first pass, 5–9 h per annual refresh |
| R17 | [Stitch-first technology stack review](R17-tech-stack-stitch-supabase.md) | Recommendation pending approval | React/Vite/Tailwind + FastAPI + Supabase PostgreSQL/Auth; preserves Python experiments |
| R18 | [Website UI and screen inventory](R18-website-ui-and-screen-inventory.md) | Researched; designs pending | Competitor UI evidence, 22 core screen proposals + optional comparison, controls and responsive layouts |
| R19 | [Messaging interface](R19-messaging-ui.md) | Complete + implemented | One scrolling history inside a height-owning shell; unread, grouping, date separators, paging that holds the reader's place; 11 new browser tests |

## Experiments

Both are reproducible, offline and tested.

| Experiment | What it measures | Run it |
|---|---|---|
| [Peer matching](../../experiments/peer_matching/) | Eight scorers on a seeded synthetic cohort: mutual acceptance, nDCG, coverage, cold start, latency | `python3 evaluate.py --n 300`, `python3 -m unittest test_scorers` |
| [Programme recommendation](../../experiments/programme_recommendation/) | Three-valued rule engine on 96 golden-set cells; constraint violations of an eligibility-blind baseline | `python3 evaluate.py`, `python3 -m unittest test_eligibility` |

Raw outputs and the figure are in [`assets/`](assets/). The figure is generated by
`experiments/peer_matching/make_chart.py`.

## Evidence and honesty conventions

- Every study has an **evidence ledger** with a level (E1–E5), access date and
  reuse terms. The scale is defined in
  [RESEARCH_PLAN.md §9](../../RESEARCH_PLAN.md).
- **E1** official primary · **E2** peer-reviewed · **E3** vendor documentation ·
  **E4** source-code inspection · **E5** our own measurement or inference.
- Synthetic results are labelled "simulated" wherever they appear. They compare
  strategies; they are not real-world accuracy.
- Published benchmarks are cited as others' results and never presented as ours.
- Product capabilities are reported as vendor claims, not tested.
- No code was copied from unlicensed or GPL repositories. See
  [SOURCES](SOURCES.md).
- No personal data, credentials or academic records are stored in this folder.

## Repository layout

```text
CORE.md                     approved scope
AGENTS.md                   research and development rules
RESEARCH_PLAN.md            revised plan, work packages, rubrics
docs/research/              this folder
  R00 … R14                 studies
  DECISION-LOG.md           decisions and rejected options
  SOURCES.md                source registry
  MVP-AND-ROADMAP.md        scope, user stories, roadmap, uncertainties
  assets/                   raw experiment outputs and figure
experiments/
  peer_matching/            generator, scorers, evaluation, tests, chart
  programme_recommendation/ catalogue, rule engine, ranking, tests
```

## Updating this research

1. Read the relevant study before adding new work (AGENTS.md requires it).
2. If new evidence changes a decision, update the study **and** the
   [decision log](DECISION-LOG.md) — do not leave them inconsistent.
3. Add a new study for a genuinely new question; link it here and from the plan.
4. Re-run the experiments if you change a scorer or a rule, and replace the files
   in `assets/` so the numbers in the text stay reproducible.
5. Keep the honesty conventions: label source, sample size, and what the result
   does not show.

## Known limitations of the whole research phase

- No student interviews or usability tests were run.
- The peer benchmark uses simulated labels.
- Eight programmes were transcribed, and two of the 96 expectations had to be
  corrected during the experiment.
- The DPDP analysis is not legal advice, and the Rules were read partly through
  government summaries.
- Career Prayanam's reuse terms are unstated, so it is linked, not copied.
- No load testing; latency figures cover scoring only.
