# R17 — Technology stack review: Stitch-first frontend and managed database

**Date:** 29 December 2026  
**Status:** Recommended revision for owner approval; no implementation or cloud resources created.  
**Scope:** Revisit [R10](R10-architecture-and-stack.md) in light of the owner's Stitch design workflow and interest in Supabase/Firebase. Retain the research-backed recommendation methods, relational data model, minimal architecture and safety requirements.

**Owner clarification:** Stitch is used manually to create design references only. There is no Stitch integration, API, dependency, or runtime component to validate in this application. The application stack recommendation is separate from the design tool.

## Executive summary

**Recommended stack: React + TypeScript + Vite + Tailwind CSS, Python/FastAPI, Supabase PostgreSQL and Auth.** Use one Python backend with two independent recommendation modules, not microservices. Develop and test the web application locally; a hosted development database is appropriate for a lightweight laptop without reliable container virtualization. This is not a remote-build mandate.

The original R10 choice of Jinja2 was sensible for minimizing build tools. Stitch changes the trade-off: the owner wants a design-first workflow with reusable screen components and interactive UI. React is familiar to the owner and suits the project's dashboards, profile forms, recommendation filters, request state, chat and preferences. It does add a separate frontend build and a network/API boundary.

Supabase is the preferred managed data layer because the existing ERD is relational. It does **not** replace FastAPI or calculate recommendations automatically.

## Method and current evidence

Read CORE, AGENTS, the revised plan, R10/R11/R14, decision log, and research index. Existing research already compares peer-learning and college-predictor implementations; no need to repeat the algorithm survey. This study additionally compares the design handoff, frontend choices, authentication/data providers, deployment and developer constraints using official documentation. No Stitch screens or cloud project were available for an integration trial, so the findings are documentation-backed design proposals, not measured integration results.

## 1. Frontend and Stitch

| Option | Advantages | Trade-offs | Decision |
|---|---|---|---|
| React + Vite + TypeScript + Tailwind | Reusable components; responsive UI; fits design-first workflow and existing experience; static deployment | Separate build, state, routes and API integration; export still requires adaptation | Recommended |
| FastAPI + Jinja2 | Minimal build tooling, simple render flow, one process; original R10 option | More manual integration of a component-driven Stitch workflow and interactive states | Valid fallback for server-rendered UI |
| Next.js + React | Server-rendering, full-stack framework; useful if SEO or SSR is essential | Overlaps with dedicated Python API; extra runtime/architecture complexity for authenticated app | Defer |
| Vue/Svelte | Relevant component alternatives | Less established in the owner's workflow, no demonstrated project advantage | Not selected |

Google's [Stitch announcement](https://developers.googleblog.com/en/stitch-a-new-way-to-design-uis/) confirms frontend code export; its [2026 update](https://blog.google/innovation-and-ai/models-and-research/google-labs/stitch-ai-ui-design/) describes design iteration and handoff. Treat export as a design/code starting point, not finished React application logic. Actual formats and asset availability must be inspected per screen. The [Vite guide](https://vite.dev/guide/) lists a React TypeScript template; [Tailwind's Vite integration](https://tailwindcss.com/docs/installation/using-vite) compiles utility styles. Prefer one Tailwind version after inspecting exported code; do not copy incompatible config or CDN scripts blindly.

The updated [DESIGN.md](../../DESIGN.md) preserves the supplied visual palette, typography and semantic components with project-specific names. [R18](R18-website-ui-and-screen-inventory.md) defines proposed website screens and controls.

### Design-to-development workflow

1. Generate responsive desktop/mobile variants of **web** screens in Stitch using a consistent project design system.
2. Export screen images, available HTML/CSS/other frontend code, design tokens or design notes, and permitted assets. Keep references separately under `design/` as appropriate.
3. Convert useful markup into shared typed React components, routes and layouts; preserve approved visual decisions, not duplicated static pages.
4. Implement mock datasets and a mock API boundary first, including loading, empty, error, eligibility-unknown, request and accepted/blocked states. Mark dummy data as demo.
5. Verify responsive layouts, keyboard navigation, contrast and interaction flows. Do not equate Stitch preview buttons with working functionality.
6. Replace mock adapter with a typed FastAPI client and real authentication; preserve the UI contract. Do not request real credentials or student data in Stitch.

## 2. Database and backend-as-a-service

| Option | Fit with institutions, course offerings, rule versions, students, skills, connection relationships | Operational implications | Verdict |
|---|---|---|---|
| Supabase | Managed PostgreSQL, foreign keys, joins, constraints, transactions, Auth and RLS | Managed database and identity; configure security and backup; hosted dependency | Recommended |
| Firebase Cloud Firestore | Document/collection model; flexible, strong realtime client support | Denormalization or additional queries/coordination for many-to-many relations and versioned rule provenance; Firestore Enterprise has relational-style joins, but this does not make it the simplest fit | Not selected |
| Firebase SQL Connect | Managed PostgreSQL via Cloud SQL with GraphQL and Firebase Auth | Relational fit; additional GraphQL layer alongside FastAPI; trial/billing conditions to assess | Credible alternative, less simple here |
| Self-managed PostgreSQL + standalone auth | Excellent relational fit and maximum control | Own authentication, maintenance, backups and security; heavier burden | Fallback |
| SQLite | Simple, cheap for isolated tests | Not a substitute for production multi-user PostgreSQL and authentication/RLS tests | Tests only where appropriate |

The data model remains PostgreSQL: profile, student_subject, subject, availability_slot, connection_request, connection, message, block/report, institution, programme, programme_offering, eligibility_rule and source_registry. Use foreign keys, uniqueness constraints, transactions and source/version validity. Supabase uses PostgreSQL; this is a managed-hosting choice rather than abandoning the original data model.

## 3. Recommendation and API backend

| Layer | Selected | Rationale |
|---|---|---|
| API/framework | Python, FastAPI, Pydantic, Uvicorn | Preserves tested Python experiments; validated request/response models and OpenAPI contract |
| Database access | SQLAlchemy + psycopg (PostgreSQL) | Structured access and transactions, standard PostgreSQL portability |
| SQL migrations | Versioned Supabase SQL migrations | One source of truth for tables, constraints, grants and RLS; avoid mixing Alembic and independent SQL migrations |
| Identity | Supabase Auth, browser client via supabase-js; server validates access token | Avoid maintaining password storage/session implementation separately |
| Algorithms | Pure Python soft reciprocal/one-way peer scorer; three-valued eligibility and weighted ranking | Existing experiments support baseline feasibility, not live accuracy |
| Experiment tooling | Existing NumPy/scikit-learn only where needed | Keep runtime lean; advanced ML deferred |
| Tests | Existing unittest suites, API tests with pytest/TestClient, React/Vitest + Playwright for critical flows | Test algorithms, API authorization and UI separately |
| CI | Optional GitHub Actions | CI is helpful but local development/builds are explicitly allowed |

Django is viable, especially for admin interfaces, but would introduce framework conventions and overlap with the selected managed auth. Node/Express or Supabase-only architecture could implement CRUD, but would require porting or separately hosting the Python research modules. FastAPI preserves them directly; Supabase Edge Functions alone are not a drop-in Python backend. No model API, vector DB, GPU, Redis, broker or realtime service is required for the MVP. Text messaging uses REST polling initially; add realtime only if actual need is demonstrated.

## 4. Architecture and security contract

```text
                 Browser (React/Vite/Tailwind)
                   |                     |
                   | sign in / session   | HTTPS JSON API + access token
                   v                     v
             Supabase Auth           FastAPI (one service)
                   |                     |-- profile / connections / messages
                   |                     |-- peer-matching engine
                   |                     |-- eligibility + preference engine
                   |                     |-- catalogue administration
                   |                     |
                   +-----------> Supabase PostgreSQL
                                  (versioned SQL, source provenance)
```

- React uses Supabase Auth; regular application data flows through FastAPI. Do not expose student/marks/message tables for browser-side direct access unless expressly designed and tested later.
- FastAPI validates Supabase JWT signature (using project JWKS for asymmetric keys; provider's Auth server verification for legacy shared-secret signing), issuer, audience, expiry and subject. Check object-level authorization on every read/write; derive identity from token, not a user ID supplied by the client.
- On direct PostgreSQL connections, Supabase's request-scoped RLS identity is **not automatically applied**. Use a dedicated restricted backend DB role with limited grants; reserve migration/administrative credentials for migrations only. Put non-browser tables in a non-exposed schema or revoke Data API grants and enforce RLS on exposed tables. Test denial for anonymous and other-user access. Do not use the default elevated postgres role for routine requests.
- Only the Supabase project URL and publishable key may be exposed in frontend config. Secret/service-role keys and database credentials are server-only. An admin role is verified server-side; never trust editable user metadata for privilege.
- Configure CORS allowlist (local frontend and approved deployment domain), HTTPS, rate limits, account deletion, privacy controls and logs without tokens or sensitive academic values. Ensure blocked/unaccepted users cannot access conversations. Retain the 18+ proposal and other R11 constraints pending approval.
- Persist source links, rule versions, timestamps, eligibility explanations and unknown states. Correct known rule gaps and review real records before any genuine eligibility advice.

## 5. Development and deployment

- Local: Node + npm and Python virtual environment; Vite frontend and Uvicorn API on the laptop. Check current supported versions at scaffold time (Vite docs currently specify Node 20.19+ or 22.12+; remembered Node 22.16 is compatible with that threshold, not independently rechecked).
- Managed development Supabase: separate development/test project, synthetic seeds, version-controlled SQL migrations. The [local CLI stack](https://supabase.com/docs/guides/local-development) needs a Docker-compatible runtime; do not require that on the owner's HP laptop where virtualization has previously been unavailable. SQL migration files can still be maintained locally and applied to an explicitly designated development DB.
- For FastAPI's persistent process, select a suitable direct or session-pooler connection from the project dashboard; verify IPv4 and driver compatibility and limit pool size. Do not commit connection strings. Do not assume the cloud service is a free production SLA.
- Hosting candidates (not yet provisioned): a static host such as Vercel/Cloudflare Pages for built frontend, a Python-capable PaaS for FastAPI, and Supabase for DB/auth. Alternatively serve the built SPA from FastAPI for a single app origin. Compare quotas, sleep/cold starts, cost and connectivity at deployment time. Free Supabase projects can pause on low activity; check before demo. No paid plan or third-party service is authorized by this report.
- Keep a backup/export strategy and reproducible migrations; select region and review service terms before handling real student data.

## 6. Implementation gates

| Gate | Observable result |
|---|---|
| Design | Stitch exports inspected; shared components and responsive prototype match approved screens |
| Foundation | React/FastAPI local development, typed request/response contract and dev Supabase DB |
| Identity and safety | Verified login, expired token rejection, cross-user access denied, role restrictions, account deletion |
| Algorithms | Existing experiments rerun; corrected eligibility fixtures, separate recommendation module tests |
| Catalogue | Admin import/verification, valid academic year, actual source-cited records; no illustrative fees presented as real |
| End-to-end | Profile → peer request → acceptance → messaging; profile → eligibility → ranked recommendations → saved preferences |
| Launch readiness | Usability, data security, access controls and data freshness checked; owner authorizes deployment |

## 7. Proposed decision updates

- D13/D14: retain one logical Python backend and relational data model; replace Jinja2 with React/Vite and standalone auth with Supabase Auth. No vector DB, microservice or message broker.
- Use versioned SQL migrations rather than two independent migration systems. SQLAlchemy remains a data-access layer.
- D15–D25 and the existing algorithm/data decisions remain unchanged unless explicitly revisited.
- These are recommendations pending owner approval. Do not rewrite historical R10 findings as if they were never made. The original is preserved for comparison.

## Evidence ledger

Official sources, accessed 29 December 2026. Product features are documented, not tested in this repository; link/summarize only.

| Source | Supported facts |
|---|---|
| [Google Stitch frontend handoff](https://developers.googleblog.com/en/stitch-a-new-way-to-design-uis/) / [2026 announcement](https://blog.google/innovation-and-ai/models-and-research/google-labs/stitch-ai-ui-design/) | Frontend code export and design workflow |
| [Vite guide](https://vite.dev/guide/) / [production build](https://vite.dev/guide/build) / [Tailwind Vite](https://tailwindcss.com/docs/installation/using-vite) | React-TS template, Node requirements, static bundle, CSS integration |
| [FastAPI features](https://fastapi.tiangolo.com/features/) | API validation/OpenAPI, documentation and testing support |
| [Supabase React](https://supabase.com/docs/guides/getting-started/quickstarts/reactjs) / [Auth](https://supabase.com/docs/guides/auth) / [JWT](https://supabase.com/docs/guides/auth/jwts) | Client setup, JWT-based identity and validation |
| [RLS](https://supabase.com/docs/guides/database/postgres/row-level-security) / [Postgres roles](https://supabase.com/docs/guides/database/postgres/roles) / [API keys](https://supabase.com/docs/guides/getting-started/api-keys) / [security checklist](https://supabase.com/docs/guides/security/production-checklist) | Grants, RLS, role differences, safe key boundaries |
| [Database connection](https://supabase.com/docs/guides/database/connecting-to-postgres) / [local workflow](https://supabase.com/docs/guides/local-development/cli-workflows) / [local requirements](https://supabase.com/docs/guides/local-development) | Connection modes, migration history, Docker-compatible runtime requirement |
| [Supabase free project pausing](https://supabase.com/kb/faqs/platform/free-project-pausing) | Low-activity projects may be paused |
| [Firestore data model](https://firebase.google.com/docs/firestore/data-model) / [Enterprise joins](https://firebase.google.com/docs/firestore/pipelines/perform-joins-with-sub-pipelines) | Document model and Enterprise relational-style join feature |
| [Firebase SQL Connect](https://firebase.google.com/docs/sql-connect) / [pricing](https://firebase.google.com/docs/sql-connect/pricing) | PostgreSQL/GraphQL alternative and trial/billing considerations |
| [R04](R04-peer-matching.md), [R06](R06-college-recommendation.md), [R10](R10-architecture-and-stack.md), [R14](R14-advanced-ml.md) | Existing experiments, design and constraints; no new benchmark measured |

**Limitations:** No framework runtime benchmark, actual Stitch export test, live authentication test, hosting quotation or migration run was performed. These are the next engineering validation steps, not reasons to repeat the broad research.
