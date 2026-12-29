# R10 — Architecture and technology stack

**Status:** Complete as a recommendation; nothing built yet. **Date:** 29 December 2026.

**Follow-up:** [R17 — Stitch-first technology stack review](R17-tech-stack-stitch-supabase.md) recommends React/Vite/Tailwind and Supabase Auth + PostgreSQL, pending owner approval. The original R10 recommendation below is preserved as historical evidence.

## Executive summary

The system is a small, data-heavy web application with two scoring modules that
must be testable outside the web layer. The recommended architecture is:

- **One Python service** (FastAPI) serving both JSON endpoints and server-rendered
  pages, so there is one deployment, one codebase and no separate frontend build.
- **PostgreSQL** as the store, with a plain relational schema. A vector extension is
  available later if semantic matching is justified, but is not needed now.
- **Two pure-Python scoring modules** (peer matching, eligibility and ranking) that
  depend on data, not on the web framework, so the golden-set tests in R04/R06 run
  in CI in seconds.
- **Server-rendered HTML with a little progressive enhancement** instead of a
  single-page app, because the users are on phones, the pages are form-and-list
  shaped, and one developer cannot maintain two build systems.

Measured latency supports this: brute-force peer scoring is about 0.3 ms per query
at 300 students and about 5 ms at 5,000 in pure Python (R04), so no search
cluster, vector database or cache layer is required for the MVP.

## Research objectives

1. Choose module boundaries that keep the two scoring problems testable.
2. Choose a stack a single BCA student can build, deploy and explain.
3. Show the data model and API surface.
4. Compare alternatives with licence and effort, and record the trade-offs.

## Existing software and implementations

| Implementation | Architecture | Evidence | What we take or avoid |
|---|---|---|---|
| [skill_swap](https://github.com/sahilppatel1807/skill_swap) | Monolithic Flask app with blueprints, SQLAlchemy, Alembic and Jinja templates | E4 | Take: monolith plus migrations; avoid: no licence, so no code reuse |
| [Avanti college-predictor](https://github.com/avantifellows/college-predictor) | Next.js API routes plus data build scripts | E4 | Avoid: a separate frontend build for a smaller team; take: data build scripts as a pattern |
| [StudyBuddyMatchingWithAI](https://github.com/ASHRITHAPENKE/StudyBuddyMatchingWithAI) | FastAPI service with a matcher module and tests | E4 | Take: scorer as a pure module behind an API |
| [ComPAIR](https://github.com/ubc/compair) | Django app with pluggable algorithm packages | E4 | Take: algorithm interfaces with their own tests |

## Component view

```text
+---------------------------- browser (mobile first) ----------------------------+
|  server-rendered pages: profile, peer list, programme list, preference list,    |
|  requests, messages, admin catalogue                                            |
+-------------------------------------+-------------------------------------------+
                                      | HTTPS, session cookie
+------------------------------------- v ------------------------------------------+
|  FastAPI application                                                             |
|                                                                                  |
|  routers/          auth, profile, peers, programmes, requests, messages, admin    |
|  services/         peer_matching.py   eligibility.py   ranking.py   catalogue.py  |
|  models/           SQLAlchemy tables (see ERD)                                    |
|  templates/        Jinja2, with a strings/ translation file                       |
|  jobs/             request expiry, stale-catalogue report (cron or startup task)   |
+-------------------+----------------------------------+---------------------------+
                    |                                  |
          +---------v---------+              +---------v-----------+
          |  PostgreSQL        |              |  source_registry     |
          |  students, subjects|              |  + rule_versioning   |
          |  programme data    |              |  (admin maintained)  |
          +--------------------+              +----------------------+
```

Deliberate absence: no message broker, no microservice split, no container
orchestration, no client-side state store.

## Data model (ERD)

```text
student 1---* student_subject *---1 subject
student 1---* availability_slot
student 1---* connection_request *---1 subject
student 1---* connection (as student_a / student_b) 1---* message
student 1---* block
student 1---* programme_preference *---1 programme_offering

institution 1---* programme_offering *---1 programme
programme_offering 1---* eligibility_rule *---1 source_registry
programme_offering 1---1 academic_year (or denormalised column)
```

Key tables with the fields that matter for correctness:

| Table | Critical fields | Why |
|---|---|---|
| `student` | `visibility`, `age_band` or `is_adult`, `created_at` | Privacy and DPDP (R11) |
| `student_subject` | `intent`, `level`, `raw_subject_text`, `subject_id` | Direction and taxonomy gaps (R03) |
| `connection_request` | `status`, `expires_at`, `responded_at` | State machine (R08) |
| `programme_offering` | `academic_year`, `valid_until`, `verification_status`, `source_id` | Freshness (R05) |
| `eligibility_rule` | `qualification_level`, `subjects_required_all/any`, `rule_text_verbatim`, `rule_version` | Correctness (R06) |
| `source_registry` | `url`, `retrieved_at`, `sha256`, `licence`, `publisher` | Provenance (R05) |

## API surface

| Area | Endpoints |
|---|---|
| Auth | `POST /auth/register`, `POST /auth/login`, `POST /auth/logout` |
| Profile | `GET/PUT /api/me`, `POST /api/me/subjects`, `DELETE /api/me/subjects/{id}` |
| Availability | `PUT /api/me/availability` |
| Peers | `GET /api/peers?mode=helper|exchange|partner&subject=` |
| Requests | `POST /api/requests`, `POST /api/requests/{id}/accept|decline|cancel` |
| Messages | `GET /api/connections/{id}/messages?after=`, `POST /api/connections/{id}/messages` |
| Programmes | `GET /api/programmes?verdict=eligible|unknown&sort=` |
| Eligibility | `POST /api/eligibility/check` (single programme, for detail pages) |
| Preference list | `GET/PUT /api/preferences` |
| Safety | `POST /api/blocks`, `POST /api/reports` |
| Admin | `POST /admin/sources`, `POST /admin/offerings`, `POST /admin/offerings/{id}/verify|expire` |

Rules:

- Every peer response item includes `score_components`, `reasons`, `mode_label`.
- Every programme item includes `verdict`, `rules[]`, `missing_information`,
  `source`, `admission_likelihood = "not_predicted"`.
- Authorisation is object-level: a student can only read their own profile,
  requests and messages.

## Stack comparison

| Layer | Option A (recommended) | Option B | Option C | Decision reason |
|---|---|---|---|---|
| Language/framework | **Python + FastAPI** (MIT) | Django (BSD) | Node + Express/Nest | Scoring lives in Python; FastAPI is small and typed. Django would also work but brings more framework to learn at once |
| Templates | **Jinja2 server-side + small JS** | React/Next.js (MIT) | SvelteKit | One deploy, no build step, better on slow phones; SPA adds tooling for no benefit here |
| Database | **PostgreSQL** (PostgreSQL licence) | SQLite (public domain) | MongoDB (SSPL) | Relational data with joins and constraints; SQLite is fine for local dev; MongoDB's licence and modelling fit are both wrong here |
| ORM/migrations | **SQLAlchemy + Alembic** (MIT) | Raw SQL | Django ORM | Migrations matter for rule versioning |
| Auth | **Server-side sessions + Argon2/bcrypt** | JWT | OAuth only | Simpler to reason about and revoke; no need for stateless tokens |
| Similarity (future) | TF-IDF in scikit-learn (BSD-3) | pgvector (PostgreSQL licence) | FAISS (MIT) | Keeps everything in one database when needed; not used in MVP |
| Embeddings (future) | sentence-transformers + `all-MiniLM-L6-v2` (model Apache-2.0) | hosted API | – | CPU-friendly, 384-dim, no API cost; only if TF-IDF proves insufficient (R14) |
| Tests | **pytest/unittest + golden-set JSON** | Selenium only | – | Fast, deterministic; a few end-to-end tests for the request flow |
| CI | **GitHub Actions** | manual | – | Runs the two experiment test suites and lint on every push |
| Hosting | PaaS free/low tier with managed Postgres, or a college server | VM + Docker | Serverless | One process plus one database; verify current free-tier terms at deploy time |

Licences verified from the projects' own repositories or model cards on
2026-12-29 (see the evidence ledger).

## Why not the alternatives

- **Microservices:** two modules do not justify network boundaries. The eligibility
  engine is a pure function; splitting it adds failure modes.
- **A vector database:** 5,000 candidates score in 5 ms. Vector search solves a
  problem we do not yet have.
- **A frontend SPA:** doubles deployment and build complexity, and the interaction
  is form-and-list. Revisit only if an offline or app-store requirement appears.
- **JWT:** revocation and "log out everywhere" become hard; sessions are enough for
  one server.
- **Django:** viable, but the project already needs scikit-learn-style Python for
  experiments, and FastAPI's explicit request/response models make the API contract
  visible in the code, which helps the report and the tests.

## Non-functional requirements

| Requirement | Target | Basis |
|---|---|---|
| Peer recommendation latency | < 300 ms at p95 for 5,000 students | Brute force is about 5 ms CPU; the rest is network and rendering |
| Programme page load | < 2 s on a mid-range phone on 3G | Server-rendered HTML, no client bundle |
| Availability | Best effort; no uptime SLA | Student project |
| Data durability | Daily logical backup | One `pg_dump` cron |
| Privacy | No third-party analytics or ad scripts | R11 |
| Accessibility | WCAG 2.1 AA on core flows | R09 |
| Observability | Structured logs with request id; no personal data in logs | R11 |

## Testing strategy

| Layer | What | Tool |
|---|---|---|
| Scoring units | Peer scorer cases, eligibility golden set | `unittest` (already in `experiments/`) |
| API contracts | Request/response shapes, authorisation | FastAPI TestClient |
| State machine | Every legal and illegal transition | Parameterised tests |
| Data | Rule records parse and cite a source; no expired rows served | Admin test + CI check |
| End-to-end | Register → profile → request → accept → message | Playwright or manual script |
| Accessibility | Keyboard and contrast on 5 core pages | Manual checklist |

## Deployment plan

1. Local: `uvicorn` + SQLite (fastest loop) or a local Postgres container.
2. Staging: one PaaS web service + managed Postgres; run migrations on release.
3. Production (if the owner approves): same as staging with a custom domain and
   daily backups.
4. Secrets in environment variables only; never in the repository (see the
   Dronacharya counter-example in R01).

## Findings

1. The two scoring modules are the only interesting code; everything else is
   standard CRUD. The architecture should protect and isolate them.
2. Server-side rendering is a better fit than an SPA for this audience and team
   size.
3. The measured latency removes any need for an index or vector store in the MVP.
4. Provenance tables are architectural, not cosmetic: the product's credibility
   depends on being able to show where a rule came from.

## Limitations

- No load testing was performed; latency figures cover scoring only.
- Hosting costs are deliberately not quantified, because free-tier terms change;
  they must be checked at deployment time.
- The stack choice assumes one developer comfortable with Python; if the team is
  stronger in JavaScript, the same architecture with Express/Jinja-equivalent is
  acceptable and the scoring modules could be ported.

## Recommended decisions

1. FastAPI + Jinja2 + PostgreSQL + SQLAlchemy/Alembic, server-side sessions.
2. Scoring modules as pure functions with golden-set tests in CI.
3. No vector database, no SPA, no microservices, no JWT for the MVP.
4. Provenance and rule-version tables from the first migration.
5. Daily backups and structured logs without personal data.

## Implementation implications

- Create the repository layout as `app/{routers,services,models,templates}` plus
  `experiments/`; keep the experiments importable by the service tests.
- Add Alembic before the second table; retrofitting migrations is painful.
- Store configuration in `.env.example` with no real secrets.
- Write the two golden-set suites first; they define the API contracts.

## Evidence ledger

| Source | Level | Accessed | Claim supported | Licence |
|---|---|---|---|---|
| [FastAPI repository](https://github.com/fastapi/fastapi) | E4 | 2026-12-29 | Framework, MIT licence | MIT |
| [scikit-learn repository](https://github.com/scikit-learn/scikit-learn) | E4 | 2026-12-29 | TF-IDF and metrics, BSD-3 | BSD-3 |
| [Next.js repository](https://github.com/vercel/next.js) | E4 | 2026-12-29 | Alternative frontend, MIT | MIT |
| [pgvector LICENSE](https://github.com/pgvector/pgvector/blob/master/LICENSE) | E4 | 2026-12-29 | PostgreSQL-style licence | PostgreSQL |
| [SQLite copyright](https://www.sqlite.org/copyright.html) | E1 | 2026-12-29 | Public domain | Public domain |
| [all-MiniLM-L6-v2 model card](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) | E1 | 2026-12-29 | Apache-2.0, 384-dim sentence encoder | Apache-2.0 |
| [R04](R04-peer-matching.md) | E5 (own) | 2026-12-29 | Latency measurements | Project |
