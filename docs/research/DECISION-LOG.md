# Technical decision log

Each decision records the alternatives considered, the evidence, and whether it is
reversible. Criteria follow the rubric in
[RESEARCH_PLAN.md §10](../../RESEARCH_PLAN.md): evidence, coverage, explainability,
cost, risk, then the tie-breakers (fewer parts, fewer dependencies, reversible).

| ID | Decision | Alternatives rejected | Evidence | Reversible? |
|---|---|---|---|---|
| D01 | Peer matching uses a **soft reciprocal score** (harmonic mean, epsilon for one-sided pairs) plus an explicit one-way helper mode | Strict mutual-exchange filter; one-way only; similarity only | R04: reciprocal soft 0.269 vs strict 0.201 mutual P@5 at n=1,000; one-way wins only the requesting-side metric | Yes, weights are configuration |
| D02 | **Strict mutual-exchange hard filter is rejected** for cohort-wide use | RiPPLE-style hard constraints on requests and availability | R04: coverage 54% vs 76%; cold-start coverage 1.7% | Yes |
| D03 | Compatibility is modelled **per subject with intent and level** | Single "skills" list; user-level level; free text | R03; skill_swap and Study-Buddy show the limitations of the alternatives | Schema change, migration needed |
| D04 | **Excluded from matching:** gender, marks, personality, learning-style labels | Study-Buddy and StudyBuddyMatchingWithAI use personality/gender | R03, R11: no evidence of benefit, sensitive data, discrimination risk | Yes, but re-inclusion needs ethics review |
| D05 | **Missing data = unknown**, never a negative; availability is a soft score with a prompt | Hard availability filter | R04: strict availability destroyed cold-start coverage | Yes |
| D06 | Eligibility is a **three-valued rule engine** (eligible / ineligible / unknown) with per-rule reasons | Binary filter; score-only; ML classifier | R06: 96/96 golden set; unknown state lets the UI ask one precise question | Yes |
| D07 | **Only eligible programmes are ranked**; unknown are listed separately; ineligible hidden but counted | Rank everything and warn; hide unknown | R06: eligibility-blind baseline put an ineligible item in 28.3% of top-5 slots | Yes |
| D08 | **No admission-chance prediction** in the MVP | Cut-off predictor like Careers360/Avanti | R06, R05: no official MGU UG cut-off dataset; KEAM prospectus warns rank ≠ entitlement | Reversible only with new data and evaluation |
| D09 | Ranking uses a **documented weighted utility** with data-confidence as a component | Pure similarity; learned ranker | R06: explainability requirement; weights visible and tunable | Yes |
| D10 | Catalogue is **manual, bounded (100–150 offerings), and source-cited** | Scraping Career Prayanam; automated PDF parsing; national catalogue | R05: no open programme-level dataset; R12: 13–22 h for 100 records | Yes |
| D11 | Every rule carries **academic year, valid_until, verbatim rule text, source page** | "Latest data" with no versioning | R05: prospectuses declare previous years invalid; Avanti's stale-file lesson | No — provenance cannot be added later cheaply |
| D12 | **Programme ≠ institution** in the data model; students build a preference list | Single "college" entity with a course field; "apply" button | R05/R06: MGU CAP allots by ordered options | Migration possible but painful |
| D13 | Stack: **FastAPI + Jinja2 + PostgreSQL + SQLAlchemy/Alembic**, server-side sessions | Django; Next.js SPA; microservices; JWT | R10: one deploy, one codebase, Python scoring, latency far under target | Yes for frontend; DB migration costly |
| D14 | **No vector database, no SPA, no message broker** in the MVP | pgvector now; React app; Redis queue | R10, R04: 5.4 ms/query at 5,000 students brute force | Yes |
| D15 | Messaging is **text-only inside accepted connections**, REST polling | WebSockets; files; video | R08: latency not needed; abuse and storage risk | Yes |
| D16 | **Registration is 18+** with a hard block below 18 | Parental consent flow; no age check | R11: DPDP s.9; consent verification is not credible for a student project | Yes, with a new consent design |
| D17 | **No third-party analytics or trackers**; logs exclude personal data | GA/Meta pixel; session replay | R11: data minimisation, dignity of student data | Yes |
| D18 | **Advanced ML is deferred** with explicit triggers | CF now; GNN; LLM explanations | R14: no labels, explainability requirement, dependency cost | Yes |
| D19 | **Explanations are rendered from score components**, never generated text | LLM-written reasons; score only | R09: consistency with the ranking; hallucination risk | Yes |
| D20 | **18+ for MVP; DPDP-aligned notices and erasure** implemented before launch | "Comply later" | R11: retrofitting consent and erasure is harder | No |
| D21 | **Kerala/MGU scope** for programmes and **KEAM** for the professional route | Nationwide catalogue; multiple universities | R05/R12: verifiability within the project window | Yes |
| D22 | **No code reuse** from the inspected repositories | Copy skill_swap or Avanti code | R01: no licence (four repos) or GPL-3.0 (two) | Yes |
| D23 | **GODL attribution** recorded per dataset in `source_registry` | Import without attribution | R05: licence requires attribution | No |
| D24 | **Exposure caps and coverage metrics** are part of the matching feature | Pure score ranking | R04, R14, Jiang et al.: popularity concentration | Yes |
| D25 | Evaluation ladder **S0–S4** with label-source labelling on every table | Report synthetic numbers as accuracy | R07 | Process decision |

## Proposed stack revision (R17 — pending owner approval)

| ID | Proposed decision | Changes | Rationale |
|---|---|---|---|
| D26 | React + TypeScript + Vite + Tailwind, using Stitch exports as design references | Revises D13/D14 frontend only | Owner's design-first workflow; accepts separate frontend build |
| D27 | Supabase PostgreSQL + Auth; FastAPI remains the application API | Revises D13 auth and hosting; retains relational DB | Managed identity, relational integrity, reduced maintenance; browser receives only publishable credentials |
| D28 | SQLAlchemy/psycopg access and versioned SQL migrations; no duplicate Alembic migration source | Revises D13 migration ownership | Preserve constraints, grants, RLS and provenance in one migration history |
| D29 | Local frontend/backend with hosted development Supabase, optional CI | Refines R10 setup | Avoid requiring Docker on the owner's laptop; no remote-only build requirement |

See [R17](R17-tech-stack-stitch-supabase.md) for comparison, security boundaries and validation gates. Prior decisions stand as historical research until owner approval.

## Proposed UI decisions (R18 — pending design approval)

- D30: One responsive website with public landing/account pages, shared student shell and separate restricted admin workspace.
- D31: Keep peer discovery, requests and accepted-only messages distinct. Keep college browse/recommendations distinct from programme eligibility and the ordered preference list.
- D32: Use the adapted [DESIGN.md](../../DESIGN.md) visual system; Stitch supplies manual design references only. No integration or competitor branding.
- D33: Comparison is optional and only if approved and verifiable data supports useful comparison. No expansion into unsupported features.

See [R18](R18-website-ui-and-screen-inventory.md) for competitor evidence, proposed routes, actions, state variants and design sequence.

## Messaging interface decisions (R19 — implemented)

- D34: The messages screen **owns the viewport height** (one scrolling history between a fixed header and a fixed composer); the document never scrolls. Rejected: a capped history (`max-h-[60dvh]`) inside a scrolling page.
- D35: Unread is **reader-private and cleared on open**; the in-thread divider is anchored on the *n*-th newest message from the peer, not on `length - unread`. Rejected: receipts visible to the sender, mark-unread.
- D36: Messages **group by sender within five minutes** with one caption per group and a day separator; no per-bubble timestamp.
- D37: Safety actions (Block, Report) stay in the thread header but become **icon-only below `sm`**, so the header stays one line and the composer survives an open keyboard. Rejected: hiding them behind a menu (an extra tap for a safety control).
- D38: **No typing indicators, edits, deletions, attachments or threads**; text-only inside accepted connections (restates D15 with R19 evidence).

See [R19](R19-messaging-ui.md) for the source evidence, the measured layout numbers and the browser tests.

## Decisions deliberately left open

| Question | Why open | What would settle it |
|---|---|---|
| Exact ranking weights for programmes | Needs student feedback | S2 judged-relevance task, then a small pilot |
| Whether "study partner" mode ships in v1 | Depends on demand for symmetric matching | Usability test; ratio of helper vs partner requests |
| Whether to add a course-scoped mode (RiPPLE-like) | Only makes sense with a cooperating department | A department willing to provide course/topic lists |
| Whether NIRF data adds value | Institution-level, may mislead programme choice | Task test: do students use it, and correctly? |
| Malayalam-first UI vs bilingual | Needs native review and user testing | Localisation review and pilot feedback |
| Whether a parental-consent flow is worth building | Depends on whether first-year minors are a large share of users | Age-band counts from the pilot (18+ gate) |

## Rejected options, kept for the record

| Option | Why rejected | Revisit if |
|---|---|---|
| [Recommenders](https://github.com/recommenders-team/recommenders) library | PyTorch-scale dependency; our baselines are simpler and explainable | A learned reranker is justified (R14 triggers) |
| Career Prayanam scraping | No reuse licence found; ToS risk | An open data endpoint or permission appears |
| Avanti program data | GPL-3.0; different scope (entrance-exam routes) | We build a GPL-compatible product or get permission |
| Admission probability | No official cut-off data for MGU UG; high harm | Official multi-year programme-level data plus a validation study |
| Group sessions | Moderation capacity | A department supplies facilitators |
| Personality quiz matching | No evidence; sensitive data | Peer-reviewed evidence that it improves outcomes |
