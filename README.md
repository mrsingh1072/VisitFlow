# VisitFlow

**Current version:** email/password accounts, login/logout, private CRM records and revocable MCP access. Start at http://localhost:5173/register after running the commands below. See [Accounts and final setup](docs/ACCOUNTS_AND_SECURITY.md) and [Final verification](docs/FINAL_HANDOFF.md). Earlier phase notes are historical where superseded by these account requirements.

Every Lead. Every Visit. Every Opportunity.

VisitFlow is a real estate lead and site-visit management product for the Volopay
Product & Tech assignment. Phases 1–6 provide a complete responsive frontend and a
database-backed FastAPI REST API. Lead, visit, follow-up, and dashboard-statistics
operations persist through SQLAlchemy and an Alembic-managed schema.

Phase 4 adds the real-data dashboard, leads, site visits, follow-ups, and settings.
Phase 3 provides eight tools through the official Python MCP SDK and standalone
Streamable HTTP. Claude has not been connected. There are no AI APIs, AI keys,
notifications or payments. Email/password account screens are now implemented.

## Stack and layout

React, TypeScript, Vite, Tailwind CSS, React Router, Lucide React; Python 3.11+,
FastAPI, Pydantic v2, SQLAlchemy 2.x, Alembic, psycopg, and email-validator.
Production database: PostgreSQL. Local development and automated tests: SQLite.
Tests use pytest, FastAPI TestClient with HTTPX2, and the official MCP Client.

    VisitFlow/
      frontend/                 Complete Phase 4 React application
      backend/
        app/
          api/                  HTTP routes and request dependencies
          core/                 Settings and centralized error handling
          database/             Base, engine/session factory, UTC type
          mcp/                  Official SDK server and eight service adapters
          models/               Typed entities and status enums
          schemas/              Separate create/update/response schemas
          services/             Reusable database-backed business operations
          main.py
        migrations/
          versions/0001_initial_crm_schema.py
          env.py
          script.py.mako
        tests/
        scripts/inspect_mcp.py    Read-only official-client discovery
        .env.example
        alembic.ini
        pytest.ini
        requirements.txt
        requirements-dev.txt
        requirements-lock.txt
      docs/
        ARCHITECTURE.md
        DEVELOPMENT_PLAN.md
        PHASE_1_CHECKS.md         Historical Phase 1 verification
        PHASE_2_CHECKS.md         Historical Phase 2 verification
        MCP_SETUP.md
        PHASE_3_CHECKS.md
      .gitignore
      README.md

## Backend setup (PowerShell)

Use Python 3.11+. For a fresh checkout:

    Set-Location D:\VisitFlow\backend
    python -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt

For optional local configuration, copy .env.example to .env once. Preserve an
existing .env. Defaults work locally without creating a .env.

Apply migrations before starting the API:

    Set-Location D:\VisitFlow\backend
    .\.venv\Scripts\python.exe -m alembic upgrade head
    .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8001

Health: http://localhost:8001/health
Swagger: http://localhost:8001/docs
OpenAPI: http://localhost:8001/openapi.json

/health reports process liveness. It does not certify database readiness.
Business API database failures return a sanitized 503 response. The application
does not create tables or apply migrations automatically.

This phase is for local, single-workspace use. Account authentication and record ownership are now implemented. Public deployment still needs an independent operational/security review. CORS and APP_ENV alone do not provide access control; the new authenticated dependencies and service ownership checks do.

## Environment variables

| Variable | Meaning |
| --- | --- |
| DATABASE_URL | Blank in development/test uses backend/visitflow.db. Set a private PostgreSQL connection URL for production. |
| APP_ENV | development (default), test, production. Production rejects a blank database URL and SQLite. |
| SECRET_KEY | Blank reserved placeholder; unused in Phase 2. No key is generated. |
| FRONTEND_URL | One explicit HTTP(S) origin; default http://localhost:5173. No wildcard, path, query, or credentials. |

Plain postgresql:// and postgres:// URLs select the installed psycopg driver;
postgresql+psycopg:// is accepted directly. Credentials belong only in private
environment configuration. Environment variables override the backend-relative
.env. Local .env variants and database files remain ignored by Git.

## Database schema and migrations

All records have UUID primary keys and UTC created_at/updated_at timestamps.

- leads: name, normalized phone, optional email/budget/bedrooms/source/notes,
  property_type, preferred_location, status.
- site_visits: lead_id, property_name, property_location, visit_date, visit_time,
  status, optional notes.
- followups: lead_id, title, timezone-aware due_date stored in UTC, status,
  optional notes.

A lead has many visits and follow-ups. Both foreign keys use ON DELETE RESTRICT;
deleting a lead with children returns 409. Phone numbers are deliberately not
globally unique. UUIDs identify records; repeated contact details alone do not
imply that two enquiries are duplicates.

Budgets use Numeric(14,2), must be positive when provided, and serialize as exact
decimal strings. Statuses have database CHECK constraints. Useful indexes cover
lead names/phones/status/location/creation, visit lead/date/status-time, and
follow-up lead/status-due-date.

Generate and review a new migration after changing models:

    .\.venv\Scripts\python.exe -m alembic revision --autogenerate -m "description"
    .\.venv\Scripts\python.exe -m alembic upgrade head
    .\.venv\Scripts\python.exe -m alembic current
    .\.venv\Scripts\python.exe -m alembic check

Review every autogenerated migration before applying it. Downgrading can remove
data; the automated suite tests downgrade only on disposable temporary databases.

## REST endpoints

| Resource | Collection | Item |
| --- | --- | --- |
| Leads | GET, POST /api/leads | GET, PATCH, DELETE /api/leads/{lead_id} |
| Site visits | GET, POST /api/visits | GET, PATCH, DELETE /api/visits/{visit_id} |
| Follow-ups | GET, POST /api/followups | GET, PATCH, DELETE /api/followups/{followup_id} |
| Dashboard | GET /api/dashboard/stats | — |
| Health | GET /health | — |

Successful creates return 201, reads/updates return 200, and deletes return 204.
All list endpoints return items, total, page, page_size. Page size defaults to 20
and is capped at 100; pages start at 1 and are capped at 100000.

Lead query parameters: search (literal case-insensitive name or phone substring),
status, location (case-insensitive substring), page, page_size, sort_by, sort_order.
Allowed sort fields: created_at, updated_at, name, budget, status,
preferred_location. Direction: asc/desc. Default: newest first. Ties use UUID.

Visit filters: date (YYYY-MM-DD), status, lead_id, page, page_size.
Follow-up filters: status, lead_id, page, page_size.
Missing parent references return 404. Malformed UUIDs and invalid values return
422. Empty PATCH returns 400. PATCH changes only supplied fields; null clears
optional fields and is rejected for required fields. Unknown input fields fail
validation.

Lead statuses: New, Contacted, Interested, Converted, Lost.
Visit statuses: Scheduled, Completed, Cancelled, Rescheduled.
Follow-up statuses: Pending, Completed, Cancelled.

Visit date/time are wall-clock values in Asia/Kolkata; timezone suffixes on
visit_time are rejected. Follow-up due_date must be an ISO 8601 datetime with an
explicit offset, e.g. 2027-01-15T10:00:00+05:30; responses use UTC. Historical dates
are allowed for recording past business activity. Changing visit date/time marks
the record Rescheduled unless a status is explicitly supplied.

Dashboard counts are computed from database queries. Upcoming includes only
Scheduled/Rescheduled visits at or after current Indian local time. Responses
contain all requested status counts, up to five recent_leads, and up to five
upcoming_site_visits. No synthetic activity feed or hardcoded statistics exist.

Errors share the shape error: {code, message, details}. Validation details omit
submitted input/context. Database constraint conflicts return 409; unavailable
database/schema returns 503; other database failures return 500. Error responses
do not expose SQL, connection strings, or underlying driver exceptions.

## Tests and verification

    Set-Location D:\VisitFlow\backend
    .\.venv\Scripts\python.exe -m pip check
    .\.venv\Scripts\python.exe -m pytest -q

The suite migrates a fresh temporary SQLite database for each database fixture.
It never uses the development/production database for test data. Tests cover CRUD,
filters, pagination, validation, PATCH semantics, dashboard counts, timezones,
foreign keys, transactions, persistence, error privacy, Swagger, schema drift,
and migration upgrade/downgrade. PostgreSQL offline migration SQL compilation
does not substitute for integration testing against a live PostgreSQL server.

## Frontend — Phase 4

Use Node 22.12+ and npm. Installation and development (PowerShell):

    Set-Location D:\VisitFlow\frontend
    npm ci

The public API origin defaults to http://localhost:8001. For a fresh setup only,
copy frontend/.env.example to frontend/.env, or set VITE_API_BASE_URL privately.
Preserve an existing .env. Use the backend origin without a trailing /api:
the client adds the endpoint paths itself. VITE_ variables are public build-time
configuration and must never contain credentials or secrets.

Start the existing backend in another terminal:

    Set-Location D:\VisitFlow\backend
    .\.venv\Scripts\python.exe -m alembic upgrade head
    .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8001

Then start the frontend:

    Set-Location D:\VisitFlow\frontend
    npm run dev

Open http://localhost:5173. This matches the backend's default FRONTEND_URL.
If changing the frontend origin, set FRONTEND_URL in backend configuration to
that exact origin and restart the backend. If changing the backend port, update
VITE_API_BASE_URL and restart Vite. Do not bypass browser CORS protections.

Pages:
- / — Six real KPI cards, lead distribution, visit overview, recent leads,
  upcoming visits, and pending follow-ups.
- /leads — Search, status/location filters, sorting, pagination, create/edit,
  details, and confirmed deletion. /leads/{id} opens actual lead details.
- /visits — Actual lead selection, scheduling, edit/reschedule, completion,
  date/status/lead filters, pagination and confirmed deletion.
- /follow-ups — Create/edit, complete/cancel, status/lead filters, pagination
  and confirmed deletion.
- /settings — Public API address, actual health check, safe build environment,
  application details, and an explicitly unauthenticated local profile.

Dashboard data comes only from the REST API. Charts use returned status counts,
not synthetic history. Other visits are total minus upcoming/completed/cancelled.
There is no fake activity feed, automatic demo data, or localStorage persistence.

The API layer uses native fetch, typed endpoint modules, in-memory GET query
deduplication, bounded caching, and revalidation after confirmed mutations or
window focus. Errors, empty states, skeletons, toasts, disabled save controls,
confirmation dialogs, and keyboard-accessible modal behavior are shared.

Visit dates/times are shown as Indian local time; follow-up datetime-local inputs
are explicitly interpreted as IST and sent as aware UTC timestamps. Money uses
Indian rupee formatting and exact decimal strings for writes.

Verification:

    npm run typecheck
    npm run build
    npm run preview
    npm run test:e2e

test:e2e uses the installed Chrome browser and Python 3.11+. It starts its own
Vite, FastAPI and official MCP processes against a temporary migrated SQLite database, uses
free loopback ports, and removes only its own generated test records/processes.
It never seeds or changes normal development/production data. Direct Playwright
runs against an ordinary backend are guarded against. Artifacts default to
frontend/test-results, which is ignored by Git. Chrome must be installed; no
browser download is performed by the runner.

The runtime addition is Recharts. Playwright is a development-only test tool.
No backend or MCP implementation was modified for Phase 4.

See docs/PHASE_4_CHECKS.md for actual results, screenshots, file inventory, and
known limits. Phase 5 validation is recorded in docs/PHASE_5_INTEGRATION_REPORT.md.

## MCP server — Phase 3

The official Python MCP SDK 2.3.0 serves exactly create_lead, list_leads,
update_lead, schedule_visit, list_visits, update_visit, create_followup,
list_followups. MCP reuses the existing Pydantic validation, business services,
SQLAlchemy models, SessionLocal factory, and DATABASE_URL. Shared list services
now support arbitrary bounded offsets without changing REST pagination.

In a second terminal using the same backend environment:

    Set-Location D:\VisitFlow\backend
    .\.venv\Scripts\python.exe -m uvicorn app.mcp.server:app --host 127.0.0.1 --port 8002

Endpoint: http://127.0.0.1:8002/mcp. Read-only discovery:

    .\.venv\Scripts\python.exe scripts\inspect_mcp.py
    .\.venv\Scripts\python.exe scripts\inspect_mcp.py --json

New optional environment variables MCP_ALLOWED_HOSTS and MCP_ALLOWED_ORIGINS are
JSON arrays. Defaults restrict requests to loopback hosts and exact local
browser origins. Both REST and MCP must point at the same DATABASE_URL.
No real credentials or .env are generated.

MCP calls return success/data/error structured envelopes and an accurate isError
flag. Writes use the same transactions as REST; each tool call closes its session.
See [MCP setup](docs/MCP_SETUP.md) for all inputs, protocol testing, PowerShell
commands, security limits, and future remote-hosting prerequisites.

The transport supports Streamable HTTP. No deprecated SSE endpoint, inference API or deployment is included. Account tokens now protect MCP; actual Claude verification and limits are described in the accounts guide.
Authentication and workspace isolation are required before public access.
Phase 3 measured results are in docs/PHASE_3_CHECKS.md.

## Phase 5 integration validation

Baseline results: docs/PHASE_5_BASELINE.md.
Final results, security review, limitations, file inventory and exact local
commands: docs/PHASE_5_INTEGRATION_REPORT.md.

The dedicated integration suite exercises both interfaces against the same
database, all dashboard counts, explicit IST/UTC boundaries, migrations, FK
constraints, rollback, session cleanup and actual REST/MCP process restarts.
The existing test suite is preserved.

Run every backend test with isolated SQLite:

    Set-Location D:\VisitFlow\backend
    .\.venv\Scripts\python.exe scripts\run_integration.py

To additionally verify live PostgreSQL using the locally installed binaries:

    .\.venv\Scripts\python.exe scripts\run_integration.py --postgres-bin 'D:\PostgreSQL\17\bin'

This initializes a NEW disposable cluster in the Windows temporary directory,
binds loopback on a free port and stops/removes only that cluster. It does not
connect to, reset or change an existing PostgreSQL service or data directory.
Each PostgreSQL integration scenario uses a fresh UUID-named schema. Without
--postgres-bin the command explicitly reports SQLite-only; it does not claim
PostgreSQL was tested. No database credentials need to be supplied.

    Set-Location D:\VisitFlow\frontend
    npm run test:e2e

The browser runner now starts its own MCP process using the same temporary
database as REST. Additional desktop/mobile tests call the official SDK client,
compare committed fields across REST/MCP, check six displayed dashboard KPIs
against all twelve database-derived counts, and verify IST forms/display while
the browser timezone is America/Los_Angeles. Normal application data is untouched.

Public deployment remains blocked on authentication, workspace authorization,
MCP access protection and operational security controls. Phase 6 stdio readiness and manual Desktop status are documented below.

## Phase 6 — local Claude Desktop stdio support

The local stdio launcher reuses the exact eight HTTP tools and database services.
It uses the installed official SDK, with protocol-only stdout and diagnostics on
stderr. HTTP remains available on /mcp. No AI API or key was added.

    Set-Location D:\VisitFlow\backend
    .\.venv\Scripts\python.exe scripts\inspect_mcp.py --transport stdio --check-db

See docs/CLAUDE_DESKTOP_SETUP.md and docs/claude_desktop_config.example.json for
the exact absolute-path launch command and safe manual merge instructions.
No global Claude configuration was changed. The launcher loads backend/.env and
normalizes its working directory; REST and Desktop must use the same private
DATABASE_URL. The sample contains no credential.

Actual Claude Desktop was not detected locally. Automated official-client stdio,
HTTP, persistence and browser checks are separate from manual Claude chat
verification, which remains pending. See docs/PHASE_6_CLAUDE_CONNECTION_REPORT.md
for actual results, security limits and the Phase 7 handoff. Phase 7 is not started.

## Accounts and final delivery

Run Alembic upgrade head for revision 0002, then register your own account in the frontend. There is no shared default password. Existing unowned records remain preserved and can be assigned explicitly with scripts/assign_legacy.py. Logout revokes account sessions and MCP tokens. The canonical current setup, migration and MCP instructions are in docs/ACCOUNTS_AND_SECURITY.md; measured final results are in docs/FINAL_HANDOFF.md.
