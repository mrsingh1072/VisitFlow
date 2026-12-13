# VisitFlow Phase 2 handoff

Completed on 11 December 2026 in D:\VisitFlow. Phase 2 only is implemented.
Existing source was inspected and backed up before changes. The project was
extended in place. No existing source files were deleted. The frontend remains
unchanged. Phase 3 has not started.

## Implemented database schema

All three entities use UUID primary keys, typed SQLAlchemy 2.x mapped columns,
and UTC created_at/updated_at timestamps.

| Table | Fields beyond identity/timestamps | Integrity |
| --- | --- | --- |
| leads | name, phone, email, budget, property_type, preferred_location, bedrooms, source, status, notes | Required business fields; optional positive Numeric(14,2) budget; nonnegative bedrooms; status CHECK; useful lookup/filter/sort indexes. |
| site_visits | lead_id, property_name, property_location, visit_date, visit_time, status, notes | Non-null lead foreign key with ON DELETE RESTRICT; visit status CHECK; lead/date/status-time indexes. |
| followups | lead_id, title, due_date, status, notes | Non-null lead foreign key with ON DELETE RESTRICT; follow-up status CHECK; lead/status-due-date indexes. |

A lead has many visits and follow-ups. Phone numbers are normalized and
deliberately not globally unique: separate leads can share contact details.
No arbitrary contact-based deduplication constraint was imposed.

PostgreSQL is configured through DATABASE_URL and psycopg with connection pooling,
pre-ping and a connect timeout. SQLite is available for local development/tests,
with foreign keys enabled per connection. Sessions close per request; service
writes commit/refresh and failed transactions roll back.

Created and updated timestamps, and follow-up due dates, are normalized to UTC.
Follow-ups require an explicit ISO 8601 timezone offset. Visit date/time use
Asia/Kolkata local wall-clock time. Changing visit date/time automatically marks
a visit Rescheduled unless a status was explicitly supplied. Historical dates
are permitted for recording past activity.

## Implemented REST endpoints

| Path | Methods |
| --- | --- |
| /health | GET |
| /api/leads | GET, POST |
| /api/leads/{lead_id} | GET, PATCH, DELETE |
| /api/visits | GET, POST |
| /api/visits/{visit_id} | GET, PATCH, DELETE |
| /api/followups | GET, POST |
| /api/followups/{followup_id} | GET, PATCH, DELETE |
| /api/dashboard/stats | GET |

This is 17 application operations on eight paths. Swagger and OpenAPI are
available at /docs and /openapi.json.

Lead lists support name/phone search, status/location filters, pagination, and
allowlisted sorting. Visit lists support date/status/lead filtering; follow-up
lists support status/lead filtering. Page size is 1–100 and page is 1–100000.
Collections return items, total, page, page_size.

Separate Pydantic create/update/response schemas validate fields, emails, phones,
budgets, enums, dates, times, and UUIDs. PATCH changes supplied fields only; null
can clear optional fields but is rejected for required fields. Unknown fields
are rejected. Decimal budgets serialize as strings to preserve precision.

Dashboard responses calculate all requested counts from actual queries, plus
up to five recent leads and five upcoming visits. Upcoming means Scheduled or
Rescheduled at/after the current Indian local time. No synthetic activity feed
or hardcoded statistics was added.

Errors use {error: {code, message, details}}. Codes include 400 for an empty
update, 404 for missing records, 409 for related-record/constraint conflicts,
422 for invalid input, 503 for unavailable database/schema, and generic 500
responses for other failures. Validation details omit submitted input and
exception context; database errors do not expose SQL or driver exception text.

## Check 1 — Backend application startup

PASS. Uvicorn started successfully with the local development configuration.
The verification server ran on 127.0.0.1:8001 because another process was already
listening on port 8000. That existing process was left untouched. Both verification
server instances were stopped after the checks.

## Check 2 — Health endpoint

PASS. A live HTTP GET /health returned 200 and {"status":"ok"}.
Health is process liveness, not a claim of database connectivity.

## Check 3 — Swagger documentation

PASS. Live HTTP GET /docs returned 200 and Swagger UI HTML.
GET /openapi.json returned the eight expected paths, example request schemas,
response schemas, and documented structured errors.

## Check 4 — Alembic migrations

PASS. Revision 0001 was generated against an isolated empty SQLite database,
inspected, and reviewed. The revision is frozen SQLAlchemy DDL and does not
import live ORM models.

On the actual local development database:
- python -m alembic upgrade head succeeded.
- python -m alembic current returned 0001 (head).
- python -m alembic check reported "No new upgrade operations detected."

Tests also passed isolated downgrade-to-base and re-upgrade checks. No application
Base.metadata.create_all() schema creation strategy is used.

## Check 5 — Database tables

PASS. Inspected local database tables:
alembic_version, leads, site_visits, followups.

All three business table row counts were zero after verification. Tests and live
CRUD smoke records were confined to temporary databases, not local business data.
The local SQLite database is ignored by Git.

## Check 6 — Complete pytest suite and dependencies

PASS. Final python -m pytest -q: **88 passed in 12.94 seconds, no warnings**.
python -m pip check: **No broken requirements found.**

Coverage includes:
- Lead creation/list/retrieval/update/deletion, contact sharing, phone
  normalization, literal search, filters, sorting, and pagination.
- Validation of required fields, emails, phones, budget sign/precision,
  bedrooms, statuses, UUIDs, unknown fields, and safe query bounds.
- PATCH preservation of omitted fields, clearing nullable fields, rejecting
  required nulls and empty updates, and missing-record responses.
- Visit scheduling/retrieval/filtering/rescheduling/status changes/deletion,
  nonexistent parents, invalid dates/times, and required null rejection.
- Follow-up creation/retrieval/filtering/completion/deletion, UTC serialization,
  timezone requirements, numeric datetime rejection, and nonexistent parents.
- Empty dashboard, actual status counts, recent/upcoming list limits, and
  the Indian midnight boundary.
- Persistence across sessions/engine reconnect, ORM relationships, foreign
  keys, restrictive deletion, atomic rollback, and session recovery.
- Migrated schema vs ORM metadata, upgrade/downgrade/re-upgrade, and offline
  PostgreSQL migration SQL compilation.
- Health, Swagger/OpenAPI, mutation CORS, and sanitized unavailable-database
  and validation responses.

Each database fixture uses a new temporary SQLite file, applies Alembic, and
overrides the application's session dependency. Test configuration is set to an
in-memory fallback before importing the app, protecting development/production
data even if an unoverridden session were accidentally requested.

Initial tests passed with deprecation warnings. Adding Alembic path_separator=os
and replacing the deprecated HTTPX TestClient transport with supported HTTPX2
removed those warnings. Runtime additions: email-validator 2.4.0 and its
dnspython dependency. Test transport: HTTPX2/httpcore2 2.18.1 and truststore.
The updated requirements-lock.txt records exact installed versions.

## Check 7 — Relationships and transaction handling

PASS. Both child tables reference leads.id using ON DELETE RESTRICT.
API deletion with related records returned 409. Direct SQL deletion and orphan
inserts failed under database foreign-key enforcement. A failed transaction
rolled back the accompanying valid insert; the same session then successfully
committed a new record.

## Check 8 — REST CRUD over live HTTP

PASS. Against a separate migrated temporary database, live HTTP checks performed:
- Lead create/list/search/read/update.
- Visit create/read/reschedule.
- Follow-up create/read/complete.
- Dashboard verification against those exact persisted records.
- Parent deletion conflict (409).
- Child deletion and then successful parent deletion (204).
- Return to empty dashboard state.

Expected 201/200/204/409 responses were observed. The temporary database was
discarded after verification. No demo data was seeded into development storage.

## Check 9 — Frontend intact

PASS. All **15** frontend source/config files matched their Phase 1 SHA-256 hashes
byte-for-byte, including the original empty-folder markers. No frontend source or
configuration file was added or deleted. Generated dependencies/dist were
excluded from this comparison. The frontend build was not rerun in Phase 2
because the frontend was unchanged.

## Check 10 — AI exclusions and environment protection

PASS. Application/test Python sources were checked for AI/MCP imports, inference
endpoints, and common AI key patterns. Dependency locks were checked for AI/MCP
packages. No such integration, key pattern, or SDK was found. The unchanged
frontend retains the Phase 1 exclusion check.

DATABASE_URL and SECRET_KEY remain blank in .env.example. No real .env was
generated. git check-ignore confirmed local .env variants and the development
database are ignored while .env.example remains trackable. No AI functionality,
MCP server/tools, Claude connection, payment, subscription, notification, or
authentication UI was implemented.

## Created files

- backend/alembic.ini
- backend/app/api/dashboard.py
- backend/app/api/dependencies.py
- backend/app/api/followups.py
- backend/app/api/leads.py
- backend/app/api/router.py
- backend/app/api/visits.py
- backend/app/core/errors.py
- backend/app/database/types.py
- backend/app/models/entities.py
- backend/app/models/enums.py
- backend/app/schemas/common.py
- backend/app/schemas/dashboard.py
- backend/app/schemas/followup.py
- backend/app/schemas/lead.py
- backend/app/schemas/visit.py
- backend/app/services/common.py
- backend/app/services/dashboard.py
- backend/app/services/followups.py
- backend/app/services/leads.py
- backend/app/services/visits.py
- backend/migrations/env.py
- backend/migrations/script.py.mako
- backend/migrations/versions/0001_initial_crm_schema.py
- backend/tests/conftest.py
- backend/tests/test_api_contract.py
- backend/tests/test_dashboard.py
- backend/tests/test_database.py
- backend/tests/test_followups.py
- backend/tests/test_leads.py
- backend/tests/test_visits.py
- docs/PHASE_2_CHECKS.md

## Modified files

- README.md
- backend/.env.example
- backend/app/core/config.py
- backend/app/database/base.py
- backend/app/database/session.py
- backend/app/main.py
- backend/app/models/__init__.py
- backend/requirements-dev.txt
- backend/requirements-lock.txt
- backend/requirements.txt
- backend/tests/test_config.py
- backend/tests/test_health.py
- docs/ARCHITECTURE.md
- docs/DEVELOPMENT_PLAN.md

No existing source files were deleted. The original source backup is retained
in this chat workspace's work/phase2-baseline directory. Generated dependency
files, Python caches, test caches, and the new empty local database are excluded
from the source-change inventory.

## Run the backend

Dependencies are installed in the existing virtual environment. In PowerShell:

    Set-Location D:\VisitFlow\backend
    .\.venv\Scripts\python.exe -m alembic upgrade head
    .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

If port 8000 remains occupied, use --port 8001 and open:
http://localhost:8001/health and http://localhost:8001/docs.

For a fresh environment, install requirements-lock.txt. Runtime-only requirements
are in requirements.txt; requirements-dev.txt includes pytest and HTTPX2.
No PowerShell execution-policy change is needed.

Generate future migrations with:
python -m alembic revision --autogenerate -m "description"
Review the resulting file before python -m alembic upgrade head.

## Outstanding limits and Phase 3 readiness

No failing Phase 2 checks remain. Live PostgreSQL connectivity was not tested
because no PostgreSQL server/credentials were configured. PostgreSQL migration
SQL compilation passed, which is not a substitute for live integration testing.

The API remains unauthenticated and single-workspace for local development,
as requested. Authentication, authorization, and workspace isolation must be
implemented and verified before public access or a public MCP deployment.
CORS and APP_ENV=production are not authorization.

The backend is ready for Phase 3 MCP development against these shared services.
**Phase 3 has not started and requires the user's explicit approval.**
