# VisitFlow Phase 3 handoff

Completed on 11 December 2026 in D:\VisitFlow. Scope: MCP server development only.
The existing project, models, schemas, services, database/session configuration,
routes, environment examples, dependency files, and original tests were inspected.
No prior MCP implementation existed. All 88 existing backend tests passed before
implementation. Source files were backed up before changes.

## MCP architecture

Official stable Python MCP SDK **2.3.0** is installed and pinned. Its installed
Server constructor, streamable_http_app(), Client, Tool, CallToolResult, and
TransportSecuritySettings APIs were inspected before implementation.

The standalone SDK Server at app/mcp/server.py runs separately from FastAPI,
preserving the existing REST application's code and routes. Its /mcp endpoint
uses **Streamable HTTP**, stateless operation and JSON responses. The SDK's
session-manager lifespan is preserved; the process database engine is disposed
on shutdown. No deprecated SSE endpoint or transport is configured.

The low-level SDK API publishes exact flat input schemas generated from existing
Pydantic schemas/field metadata. This preserves typed validation and supplied-only
updates without changing the public tool argument names. Responses use existing
business response schemas.

MCP tools -> existing business services -> existing SQLAlchemy SessionLocal and
configured DATABASE_URL. No separate database or REST HTTP round trip is used.
Each tool call executes synchronous database work inside one AnyIO worker and
owns its session entirely inside that worker. Sessions close safely; failed writes
roll back; successful writes commit/refresh through the existing services.

The shared paginator now supports arbitrary bounded offsets alongside unchanged
REST page/page_size semantics. Search/filter/sort queries are reused, not copied.

Both text content and structuredContent carry:
- Success: {success:true, data:{...}, error:null}
- Failure: {success:false, data:null, error:{code,message,details}}

The MCP isError flag is true for failed calls. UUIDs serialize as strings; budgets
as exact decimal strings; dates/times in ISO 8601. Validation, missing-record,
constraint and database failures use sanitized codes. SQL, submitted values,
credentials, driver text, environment values and stack traces are not exposed.
Unexpected errors log only tool name and exception class.

## All eight tools

| Tool | Status | Verified behavior |
| --- | --- | --- |
| create_lead | PASS | Validated real insert, UUID/details returned, visible through REST |
| list_leads | PASS | Actual records, search/status/location filters and bounded arbitrary offset pagination |
| update_lead | PASS | Supplied fields only, optional null clearing, missing/invalid UUID handling |
| schedule_visit | PASS | Existing lead required, valid Indian local date/time, Scheduled default, persisted visit |
| list_visits | PASS | Lead/status/date filters, pagination, persisted data |
| update_visit | PASS | Partial update, reschedule and status handling, missing/invalid visit errors |
| create_followup | PASS | Existing lead required, aware due date normalized to UTC, Pending default, persisted record |
| list_followups | PASS | Lead/status filters, pagination, persisted records |

All eight tools were discovered and called through the official client over
actual Streamable HTTP. No additional delete, follow-up-update, AI, or unrelated
tools were added.

Lists default to limit=20, offset=0; limit is 1–100 and offset is 0–1000000.
Returned list data includes items, total, limit, offset, has_more. Parent UUIDs
provide lead linkage without adding extra contact information to child responses.

## Endpoint and local startup

Local endpoint: **http://127.0.0.1:8002/mcp**.

Dependencies are installed in the existing virtual environment. To start MCP:

    Set-Location D:\VisitFlow\backend
    .\.venv\Scripts\python.exe -m uvicorn app.mcp.server:app --host 127.0.0.1 --port 8002

Run existing REST separately, using the same configuration and DATABASE_URL:

    Set-Location D:\VisitFlow\backend
    .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8001

REST health/Swagger remain /health and /docs on the REST port. No fake MCP
connection-status endpoint was added. These commands bind only to loopback;
choose another free port if occupied and update the client URL accordingly.

Read-only discovery:

    .\.venv\Scripts\python.exe scripts\inspect_mcp.py
    .\.venv\Scripts\python.exe scripts\inspect_mcp.py --json

MCP_SETUP.md includes dependency installation, migration/setup commands, all tool
inputs and response semantics, environment configuration and Inspector steps.
No Claude Desktop configuration is created.

## Check 1 — Original backend foundation

PASS before coding: **88 passed in 19.78s**.
The final combined suite also includes all original 88 tests unchanged.
No broken Phase 2 foundation was used.

## Check 2 — New MCP tests

PASS: **43 passed in 14.99s**, zero failures and no warnings.

Tests use the official MCP Client over in-process protocol streams and Streamable
HTTP through ASGI, not only direct calls to internal Python functions.

Coverage:
- Server initialization and discovery of exactly eight tools.
- Flat input schemas, required fields, read/write annotations and valid JSON schemas.
- Every requested tool and supplied-only/explicit-null update behavior.
- Lead creation/listing/updating, visits scheduling/listing/updating,
  follow-up creation/listing, UTC conversion and rescheduling.
- Filters and arbitrary offsets that are not multiples of limit.
- Invalid UUIDs, absent leads/visits, invalid enums/phones/budgets/fields,
  invalid dates/times, timezone requirements and safe pagination bounds.
- Persistent records after session/engine reconnect and new protocol connection.
- MCP-created records visible via REST; REST-created/updated records visible via MCP.
- Session closure, failed-commit rollback and no fake success.
- Sanitized operational/integrity/unexpected database errors and private-value omission.
- Untrusted HTTP Host/Origin rejection and wildcard-configuration validation.

Each test uses an isolated Alembic-migrated temporary SQLite database. Development
and production data are not used for test mutations.

## Check 3 — Complete regression suite

PASS: **131 passed in 32.38s**, **0 failed**, no warnings.
python -m pip check: **No broken requirements found.**

Command:

    .\.venv\Scripts\python.exe -m pytest -q

No Phase 2 functionality or existing test was removed to achieve this result.

## Check 4 — Actual two-process Streamable HTTP verification

PASS. Separate Uvicorn processes ran:
- MCP at 127.0.0.1:8002/mcp.
- REST at 127.0.0.1:8003.

Both used one isolated temporary migrated database and the same application
configuration. The official MCP client discovered exactly eight tools and invoked
all eight over HTTP. A lead created through MCP was retrieved through REST.
A different lead created through REST was found through MCP. Visit rescheduling,
follow-up UTC storage, REST visibility, and real dashboard counts agreed.

A new MCP connection read previously committed records. The read-only discovery
CLI also reported all eight tools over the network. Direct inspection of the
temporary database confirmed 2 leads, 1 visit, and 1 follow-up.

Only verification-owned processes were stopped. A Windows file-lock issue arose
when the helper tried to delete its temporary database directory immediately
after verification. The database handle was explicitly closed, and the remaining
known temporary directories were removed after the processes exited. Cleanup and
the preservation audit then passed. This was a verification-helper cleanup issue;
all application/protocol assertions had passed.

No temporary business data remains in the development database.

## Check 5 — Preservation

PASS. SHA-256 verification confirms:
- All **15 frontend source/config files** are byte-for-byte unchanged, with no
  added or deleted frontend files.
- The existing development database file is byte-for-byte unchanged.
- The original REST main application and API routes are unchanged.
- Existing business models, Pydantic business schemas, session factory, migrations,
  and all original test files are unchanged.
- No existing project source file was deleted.

The only shared business-code changes are the four pagination-related service
files. Settings gained validated local MCP Host/Origin allowlists.

## Check 6 — Security, AI exclusions, and environment

PASS. Source scans found no AI inference imports/endpoints or common AI key
patterns. The lock contains the official MCP SDK and its dependencies, with no
OpenAI, Anthropic, Gemini, LangChain, or Pydantic AI integration.

DATABASE_URL and SECRET_KEY remain blank in .env.example; no real .env or
credentials were generated. Git ignores local .env variants and the development
database while keeping .env.example trackable.

MCP_ALLOWED_HOSTS and MCP_ALLOWED_ORIGINS are JSON-array environment settings.
Defaults restrict hosts to loopback and origins to exact local frontend/Inspector
origins. DNS-rebinding protection stays enabled. Tests verified rejection of
untrusted Host/Origin and global wildcard settings.

No existing authentication system was available, and none was added, as requested.
These transport controls are not authentication or workspace isolation.

The SDK's transitive auth/cryptography and sse-starlette packages are dependencies
of the official SDK, not an implemented authentication system or an SSE endpoint.

## Created files

- backend/app/mcp/__init__.py
- backend/app/mcp/common.py
- backend/app/mcp/schemas.py
- backend/app/mcp/server.py
- backend/app/mcp/tools/__init__.py
- backend/app/mcp/tools/followups.py
- backend/app/mcp/tools/leads.py
- backend/app/mcp/tools/visits.py
- backend/scripts/inspect_mcp.py
- backend/tests/test_mcp.py
- docs/MCP_SETUP.md
- docs/PHASE_3_CHECKS.md

## Modified files

- README.md
- backend/.env.example
- backend/app/core/config.py
- backend/app/services/common.py
- backend/app/services/followups.py
- backend/app/services/leads.py
- backend/app/services/visits.py
- backend/requirements-lock.txt
- backend/requirements.txt
- docs/ARCHITECTURE.md
- docs/DEVELOPMENT_PLAN.md

Backups are retained in this chat workspace's work/phase3-baseline directory.
Generated caches and environment packages are omitted from the source inventory.
requirements-lock.txt pins SDK 2.3.0 and its resolved dependencies, with a platform
marker for the Windows-only pywin32 dependency.

## Known limits

- Claude is **not connected or tested**. No Claude API call, Desktop configuration,
  connection status, deployed URL or remote deployment is claimed.
- Live PostgreSQL integration remains unverified because no server/credentials
  were configured. The existing PostgreSQL-aware models/driver/migrations are reused.
- The current API/MCP services remain local single-workspace and unauthenticated.
  Authentication, workspace authorization on every operation, authorized evaluator
  access, HTTPS and reviewed production Host/Origin settings are required before
  public exposure.
- No frontend feature, dashboard, authentication UI, payment, subscription,
  notification or unrelated feature was implemented.
- No failing Phase 3 application/protocol checks remain.

## Exact next steps for Phase 4 — awaiting approval

Use the user's next Phase 4 brief to confirm scope. Proposed frontend integration:
1. Inspect the original frontend and dashboard reference.
2. Build responsive navigation and business pages using the existing design tokens.
3. Wire dashboard, leads, visits, follow-ups and settings to actual REST data.
4. Add functional forms, filtering/sorting/pagination, confirmations and clear
   loading/empty/error states.
5. Verify human edits persist and UI values agree with database-backed statistics;
   run the frontend build and relevant end-to-end checks.

Public hosting/security and actual Claude connection remain separately approved
work. **Phase 3 is complete. Phase 4 has not started and requires approval.**
