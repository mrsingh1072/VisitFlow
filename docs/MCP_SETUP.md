# VisitFlow MCP setup — Phase 3

> Current account-aware behavior supersedes earlier unauthenticated phase notes. See [Accounts and security](ACCOUNTS_AND_SECURITY.md) for login/logout, ownership, private MCP tokens and the actual Desktop findings.

## What is implemented

VisitFlow exposes eight deterministic business tools using the official Python
MCP SDK **2.3.0**. A compatible MCP client can discover tool schemas and invoke
the tools through Streamable HTTP. Claude can act as such an external client in
a future approved connection phase. VisitFlow does not call Claude, OpenAI, or
any other inference API.

The official SDK's stable v2 interfaces were checked against the installed
package before coding: Server constructor handlers, streamable_http_app(),
Client, Tool, CallToolResult, and TransportSecuritySettings.
References: [official SDK](https://github.com/modelcontextprotocol/python-sdk),
[v2 low-level server](https://py.sdk.modelcontextprotocol.io/advanced/low-level-server/),
[testing](https://py.sdk.modelcontextprotocol.io/get-started/testing/).

The low-level SDK Server is intentional: it publishes flat input schemas derived
from VisitFlow's existing Pydantic models and returns consistent structured
results with explicit isError. This keeps partial-update semantics and avoids
duplicating validation rules in Python function signatures.

## Architecture and shared data

Standalone MCP: app/mcp/server.py, served by Uvicorn on a separate local port.
REST: existing app/main.py, unchanged.

MCP -> typed adapter -> existing business service -> SQLAlchemy SessionLocal ->
the same configured database used by REST.

Each call runs synchronous service work in an AnyIO worker. The worker creates,
uses, serializes results from, and closes one session. Failed operations roll
back. Writes commit and refresh through existing services. No HTTP calls to the
REST API, fake records, duplicate business queries, or separate MCP database are
used. Tests can inject a temporary session factory explicitly.

The SDK owns Streamable HTTP request handling and lifespan. JSON responses and
stateless HTTP are enabled; there is no deprecated SSE transport or /sse route.
The SDK has a transitive sse-starlette dependency; its presence does not mean
VisitFlow runs the deprecated SSE transport.

## All eight tools

| Name | Inputs | Result |
| --- | --- | --- |
| create_lead | name, phone, property_type, preferred_location; optional email, budget, bedrooms, source, notes, status (New default) | Saved lead UUID and details |
| list_leads | optional search, status, preferred_location, limit, offset | Matching leads and pagination |
| update_lead | lead_id; optional name, phone, email, budget, property_type, preferred_location, bedrooms, source, notes, status | Updated saved lead |
| schedule_visit | lead_id, property_name, property_location, visit_date, visit_time; optional notes | Saved visit, Scheduled by default |
| list_visits | optional lead_id, status, visit_date, limit, offset | Matching visits and pagination |
| update_visit | visit_id; optional property_name, property_location, visit_date, visit_time, status, notes | Updated saved visit |
| create_followup | lead_id, title, due_date; optional notes | Saved follow-up, Pending by default |
| list_followups | optional lead_id, status, limit, offset | Matching follow-ups and pagination |

There are exactly eight exposed tools; delete and follow-up-update tools are not
added. Those operations remain available through existing REST endpoints.

List defaults: limit 20, offset 0. Limit is 1–100; offset is 0–1000000.
Offsets need not be multiples of limit. List data contains items, total, limit,
offset, has_more. Filters run in the existing services, including literal
case-insensitive lead name/phone search and preferred-location substring search.

UUIDs serialize as strings, budgets as exact decimal strings, dates/times as ISO
8601 values. Visit date/time are Asia/Kolkata wall-clock values (YYYY-MM-DD and
HH:MM[:SS], no offset on visit_time). Follow-up due_date requires an explicit
timezone offset and returns UTC, e.g. 2027-01-15T10:00:00+05:30 becomes
2027-01-15T04:30:00Z. Existing historical-date rules remain unchanged.

Updates change only supplied fields. Omitted optional fields remain unchanged;
null explicitly clears nullable fields. Required fields reject null. Empty
updates fail. Rescheduling reuses the existing Rescheduled-status rule.
Missing lead/visit IDs fail clearly, and parent existence is validated.

## Response and failure semantics

A successful result has:

    {"success": true, "data": {...}, "error": null}

A failed result has:

    {"success": false, "data": null,
     "error": {"code": "not_found", "message": "Lead not found", "details": []}}

Both appear as JSON text content and structuredContent. The MCP result isError
flag is false on success and true on failure. Validation errors include field
locations/messages, without submitted values, validation context, SQL, stack
traces, credentials, or environment values.

Error codes include validation_error, not_found, empty_update, unknown_tool,
database_conflict, database_unavailable, database_error, internal_error.
A failure never returns a success envelope. Unexpected failures log only the
tool name and exception class, not the exception text or private values.

## Dependencies and environment (Windows PowerShell)

Use the existing backend directory and virtual environment:

    Set-Location D:\VisitFlow\backend
    .\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
    .\.venv\Scripts\python.exe -m pip check
    .\.venv\Scripts\python.exe -m alembic upgrade head

For runtime-only installation, requirements.txt includes mcp>=2.3,<3; the exact
verified Windows dependency set is pinned in requirements-lock.txt. The Windows
pywin32 pin has a platform marker. Do not install a separate third-party
FastMCP package.

The existing .env file or environment variables configure both processes:

| Variable | Purpose |
| --- | --- |
| DATABASE_URL | Same private SQLAlchemy URL for REST and MCP. Blank in development/test falls back to backend/visitflow.db. Production requires PostgreSQL. |
| APP_ENV | development, test, production. Does not enable authentication. |
| SECRET_KEY | Unused reserved placeholder; no key is generated. |
| FRONTEND_URL | Existing REST CORS origin. |
| MCP_ALLOWED_HOSTS | JSON array of allowed HTTP Host values. Defaults to loopback hosts with optional port wildcards. |
| MCP_ALLOWED_ORIGINS | JSON array of exact browser origins. Defaults to local frontend and Inspector origins. |

.env.example contains safe defaults and blank credential placeholders. Copy it
only for a fresh setup; preserve an existing .env. Run both processes from the
same configuration. Different DATABASE_URL overrides create different databases,
so do not accidentally set per-terminal overrides to different values.

## Start locally

Terminal 1, existing REST backend:

    Set-Location D:\VisitFlow\backend
    .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8001

Terminal 2, MCP:

    Set-Location D:\VisitFlow\backend
    .\.venv\Scripts\python.exe -m uvicorn app.mcp.server:app --host 127.0.0.1 --port 8002

Local MCP endpoint: **http://127.0.0.1:8002/mcp** (no trailing slash required).
REST health: http://127.0.0.1:8001/health.
REST Swagger: http://127.0.0.1:8001/docs.

Stop servers with Ctrl+C. Port numbers are choices, not hardcoded database
settings; choose another free local port if occupied. Update the client URL to
match. There is no invented MCP connected-status endpoint.

## Inspect and test

While MCP is running, read-only discovery with the official SDK client:

    Set-Location D:\VisitFlow\backend
    .\.venv\Scripts\python.exe scripts\inspect_mcp.py
    .\.venv\Scripts\python.exe scripts\inspect_mcp.py --json

Use --url http://127.0.0.1:PORT/mcp for a different port.

Alternatively use the official Inspector:

    npx @modelcontextprotocol/inspector

Choose Streamable HTTP and enter http://127.0.0.1:8002/mcp. Then connect and list
tools. Local origin http://localhost:6274 (or http://127.0.0.1:6274) is allowed
by default. If Inspector uses another origin, add that exact origin privately
to MCP_ALLOWED_ORIGINS. Inspector calls can mutate real data; use a disposable
configured database for experiments.

Automated protocol tests use temporary Alembic-migrated databases:

    .\.venv\Scripts\python.exe -m pytest tests/test_mcp.py -q
    .\.venv\Scripts\python.exe -m pytest -q

Tests use the official MCP Client, including Streamable HTTP, and verify
MCP-created data through REST and REST-created data through MCP. They do not
write development/production data.

## Security and remote hosting requirements

No existing authentication system is present and none is added in Phase 3.
Bind locally and use non-sensitive test data. The SDK's DNS-rebinding protection,
Host allowlist, browser-Origin validation, and request-body bound remain enabled.
They are not authentication or tenant isolation.

Before opening the endpoint publicly, implement and verify authentication,
workspace authorization on every read/write, authorized evaluator access,
HTTPS, explicit production Host/Origin configuration, operational controls and
production PostgreSQL configuration/operational verification. Keep secrets out of repositories and tool
results. The current production database setting alone is not public readiness.

There is no deployed MCP URL. Claude has not been connected or tested. This
phase creates no Claude Desktop configuration, Claude API call, AI API key,
authentication UI, deployment, or frontend change. Actual connector compatibility
and an end-to-end Claude workflow remain for a later approved phase.

## Phase 5 verification

The exact local endpoint remains http://127.0.0.1:8002/mcp using stateless
Streamable HTTP with JSON responses. It is separate from the REST server on
8001; both must use the SAME DATABASE_URL. The tested official SDK client
initializes sessions, discovers all eight tools, validates schema shape, invokes
real tools, receives structured and text results, and propagates tool failures.

    Set-Location D:\VisitFlow\backend
    .\.venv\Scripts\python.exe scripts\run_integration.py --postgres-bin 'D:\PostgreSQL\17\bin'

This uses a NEW disposable loopback PostgreSQL cluster plus temporary SQLite,
including actual network processes and restart persistence. It never accesses
the existing PostgreSQL service's database. Omitting --postgres-bin runs SQLite
only and says so explicitly. See PHASE_5_INTEGRATION_REPORT.md for exact results.

    Set-Location D:\VisitFlow\frontend
    npm run test:e2e

The browser runner owns a temporary REST/MCP/Vite stack and verifies the same
record UUIDs/fields and dashboard data through all interfaces. The helper uses
the official Python Client, not handwritten JSON-RPC or mocked tool responses.

DNS-rebinding, Host and Origin checks do not restrict an authorized local
process from reading/writing all current records. There is no MCP user identity,
workspace isolation, OAuth/token gate, permission model or public deployment.
Claude has not been connected or tested. Phase 6 adds local stdio support; actual Desktop verification remains pending.

## Phase 6 — same tools over local stdio

Shared registration now lives in app/mcp/registration.py. The existing
app.mcp.server HTTP entry point remains compatible. Local hosts can launch:

    Set-Location D:\VisitFlow\backend
    $env:PYTHONPATH = 'D:\VisitFlow\backend'
    .\.venv\Scripts\python.exe -u -m app.mcp.stdio

That process waits for MCP messages; it is not an HTTP server. The installed
official SDK owns stdio framing; stdout contains protocol only and diagnostics
go to stderr. The process normalizes cwd and uses the existing Settings/SessionLocal.
Each tool call retains its existing transaction/session ownership.

Read-only official-client discovery and a database probe:

    .\.venv\Scripts\python.exe scripts\inspect_mcp.py --transport stdio --check-db
    .\.venv\Scripts\python.exe scripts\inspect_mcp.py --transport stdio --json

--check-db calls list_leads(limit=1), reports connectivity without printing record
contents and does not mutate data. HTTP remains the default inspector transport;
--url and --check-db also work with the existing local HTTP server.

See CLAUDE_DESKTOP_SETUP.md for the exact example, manual backup/merge/restart,
troubleshooting, A–F natural-language test plan, timezone/ambiguity requirements
and future remote prerequisites. Claude Desktop was not detected locally; no
actual Claude connection or natural-language action is claimed. The example
configuration was tested by automated official SDK clients only. No global
Desktop settings, AI key/API, public endpoint or deployment were added.
