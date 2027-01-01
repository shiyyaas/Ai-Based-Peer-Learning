# CampusBridge API

FastAPI service backing the CampusBridge frontend: accounts, peer discovery,
connection requests, messaging, reports and moderation, plus the higher-education
catalogue and the eligibility/ranking engines.

PostgreSQL is the only store. Migrations in `../supabase/migrations` are the
single source of truth for the schema, row-level security policies and triggers.

## Layout

| Path | Purpose |
|---|---|
| `app/main.py` | App factory, middleware, routers, error handlers |
| `app/routers/` | HTTP endpoints grouped by domain (`auth`, `me`, `peers`, `connections`, `messages`, `reports`, `catalogue`, `admin`, `snapshot`) |
| `app/services/` | Use-case layer; each service owns its transactions |
| `app/repositories/` | SQL access, one module per aggregate |
| `app/engines/` | Pure functions: `peer_matching`, `programme_ranking`, `eligibility` |
| `app/security.py` | Password hashing, JWT issue/verify, rate limiting |
| `app/errors.py` | Problem-style error responses, incl. database integrity mapping |
| `scripts/dev_db.py` | Create, migrate and seed the database |
| `tests/` | API, engine and RLS tests |

## Local setup

```bash
cd backend
pip install -r requirements.txt

# PostgreSQL on 127.0.0.1:5433 (adjust DATABASE_URL to taste)
python -m scripts.dev_db --reset --demo      # drop, create, migrate, seed + demo students
python -m scripts.dev_db --migrate           # apply pending migrations only
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Configuration is read from the environment or `backend/.env`:

| Variable | Default | Notes |
|---|---|---|
| `DATABASE_URL` | `postgresql://postgres@127.0.0.1:5433/campusbridge` | Required in every environment |
| `JWT_SECRET` | `dev-only-change-me` | Must be a random string of 32+ characters outside development |
| `AUTH_PROVIDER` | `local` | `supabase` delegates registration and password flows to Supabase Auth |
| `CORS_ORIGINS` | `http://127.0.0.1:5173,http://localhost:5173` | Comma separated |
| `REGISTER_RATE_LIMIT`, `LOGIN_RATE_LIMIT`, `MESSAGE_RATE_LIMIT`, `TICKET_RATE_LIMIT` | `5`, `10`, `30`, `30` per `RATE_LIMIT_WINDOW_SECONDS` (`60`) | Raise the auth limits when running the browser suite, which registers several accounts per minute from one IP; the ticket limit caps the per-connection websocket handshake |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM` | empty, `587`, empty, empty, `CampusBridge <no-reply@campusbridge.local>` | Without a host, verification and reset mail stays in `public.email_outbox` (`GET /api/v1/dev/outbox` in development only) |

Verification and password-reset mail is always written to `public.email_outbox`
inside the transaction that caused it, then delivered over SMTP when
`SMTP_HOST` is set; a delivery failure is recorded on the row and never fails
the request.

## Realtime

The browser opens `WS /api/v1/realtime` with a one-time ticket: `POST
/api/v1/realtime/ticket` returns a ticket that is valid for 60 seconds and can
be redeemed once. In the normal browser flow the access token is never placed
in a URL. A `?token=` query parameter is still accepted when `DEV_MODE=true`,
for tools that cannot make the extra call; that path puts a real token in the
URL and is development-only.

Plain PostgreSQL gets `supabase/local/auth_shim.sql` applied first so the schema
mirrors the `auth` objects that hosted Supabase provides.

## Tests

```bash
python -m pytest -q                       # API, engines and RLS (68 tests)
```

The browser end-to-end suite lives in `../frontend/tests` and drives the real API:

```bash
cd ../frontend
npx playwright test tests/workflows.spec.ts
```

Both suites assume a seeded database and a running API. The Playwright suite
registers a handful of throwaway accounts, so start the API with
`REGISTER_RATE_LIMIT=200 LOGIN_RATE_LIMIT=200` locally to avoid tripping the
per-IP limiter mid-run.
