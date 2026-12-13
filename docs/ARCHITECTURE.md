# VisitFlow architecture — Phase 6

> Current account-aware behavior supersedes earlier unauthenticated phase notes. See [Accounts and security](ACCOUNTS_AND_SECURITY.md) for login/logout, ownership, private MCP tokens and the actual Desktop findings.

Phase 2 implements database models, migrations, services, REST APIs, and tests.
Phase 3 adds a separate official-SDK MCP transport over those same services.
The original master requirements and Phase 1 visual reference remain applicable;
Phase 5 validates the existing full stack without changing its business behavior.

## Frontend — implemented Phase 4

The existing React/TypeScript/Vite application now has a responsive shell,
desktop sidebar, mobile native-dialog drawer, global lead-search entry point,
and lazy-loaded dashboard, leads, visits, follow-ups, and settings routes.
The original Dribbble reference informed spacing, panels and hierarchy; the
specified warm-neutral/green palette remains the source of truth. No dashboard
sample customers, fake figures, decorative notifications or auth flow is copied.

| Layer | Responsibility |
| --- | --- |
| src/api | Native fetch client, safe public base URL, typed endpoint modules and consistent API errors |
| src/hooks | GET caching/deduplication, query subscriptions, search debounce, URL list state and confirmed mutations |
| src/types | Shared interfaces matching the actual Phase 2 response schemas |
| src/utils | Indian currency/date formatting, IST input conversion and supplied-field diffs |
| src/components/common | Accessible native dialogs, loading/error/empty states, badges, pagination, confirmation and toasts |
| src/components/layout | Navigation, page shell, search and honest local-user placeholder |
| src/components/{leads,visits,followups} | Validated create/edit forms and actual lead selection |
| src/components/dashboard | Recharts views derived from real status counts |
| src/pages | Feature composition, filters, lists and detail routes |

VITE_API_BASE_URL is a public backend origin; it defaults to localhost:8001 and
must contain no credentials, query or fragment. Endpoint modules append the
actual /api paths. Request timeouts and sanitized structured backend errors
provide consistent recovery. No secrets or full environment dumps are exposed.

Query entries use useSyncExternalStore and immutable snapshots. In-flight GETs
deduplicate across components and React StrictMode. Recent data is reused briefly,
then revalidated on manual refresh, window focus or confirmed mutation. Version
tracking prevents an older in-flight result from overriding a mutation refresh.
The database remains authoritative; no localStorage record store or mock dataset
is used. Query caching is transient memory only.

Mutations go through shared hooks and endpoint modules. A toast success and
invalidation occur only after a successful backend response. Forms submit
supplied changes on edit, preserve omitted fields, and clear nullable fields
explicitly. Deletion requires confirmation and displays real 409 conflicts
without dismissing the dialog. Busy dialogs keep focus inside while controls
are disabled. Escape, focus restoration, skip links and reduced-motion behavior
are supported.

Lead pickers search and paginate actual leads rather than guessing IDs or
truncating an assumed complete customer list. Visit/follow-up rows load linked
lead names through the same deduplicated query cache. Existing API endpoints are
used without backend changes.

All six dashboard KPIs come from /api/dashboard/stats. The lead chart uses its
five status counts. Visit overview groups upcoming, completed, cancelled and the
remaining actual visits. Pending follow-up rows come from /api/followups with
status=Pending. Empty charts/states do not invent data.

The design uses #F7F7F4 background, #244C3B primary, #DDE8DE sage, #20251F text,
#FFFFFF cards and #E8EAE5 borders. Muted copy uses darker readable variants;
spacing uses a 4px foundation with restrained radii and shadows. Tables become
labelled cards on narrow screens and forms stack into one column.

Follow-up inputs are explicitly IST, serialized to aware UTC timestamps.
Backend UTC timestamps render in Asia/Kolkata. Visit date/time remain local
wall-clock fields. Budget writes use decimal strings, and rupees use en-IN
number formatting.

Browser tests use Playwright with installed Chrome, desktop/mobile projects and
an isolated temporary migrated backend. They exercise real requests and browser
forms, persistence, charts/counts, filters/sort/pagination, conflicts, disabled
saving, keyboard/modal behavior, all routes, responsive overflow and recovery.
Failure tests delay/abort network requests; they do not replace business data
with fabricated responses.

## Backend and dependency boundaries

FastAPI app/main.py composes transport routers, CORS, lifespan, and exception
handlers. API routes validate typed request inputs and delegate operations to
services; they do not duplicate SQL or business rules. Separate Pydantic v2
create/update/response schemas control input and serialization. UUID parsing,
enum checks, email validation, phone normalization, budget precision, safe query
bounds, and datetime validation happen before writes.

Services receive an explicit SQLAlchemy Session. Shared CRUD helpers commit and
refresh writes and roll back failed transactions. Request-scoped sessions always
close; failed requests roll back. User-visible errors have stable codes and
sanitized messages. Validation responses omit submitted inputs and exception
context. A missing record is 404, empty PATCH is 400, conflict is 409, invalid input
is 422, and unavailable database/schema is 503. Unknown server/database failures
return generic 500 errors.

CORS uses the configured exact frontend origin and permits GET/POST/PATCH/DELETE.
It is not authentication. GET /health remains process liveness. Swagger and
OpenAPI describe all REST operations and structured errors.

This implementation is intentionally single-workspace and unauthenticated for
local development. Future authentication should resolve a workspace context in a
central dependency and require that context in the service layer, scoping every
query and write. Workspace foreign keys, authorization, evaluator access, and
cross-workspace tests must be added before exposing records publicly. There is
no claim of existing tenant isolation or production security.

## Relational schema

| Table | Important columns | Relationships and constraints |
| --- | --- | --- |
| leads | UUID id; name; phone; email; Numeric(14,2) budget; property_type; preferred_location; bedrooms; source; status; notes; timestamps | Positive optional budget, nonnegative optional bedrooms, lead status CHECK. Phone is not globally unique. |
| site_visits | UUID id; lead_id; property_name; property_location; date; local time; status; notes; timestamps | Many visits to one lead. Non-null FK with ON DELETE RESTRICT; visit status CHECK. |
| followups | UUID id; lead_id; title; UTC due_date; status; notes; timestamps | Many follow-ups to one lead. Non-null FK with ON DELETE RESTRICT; follow-up status CHECK. |

Python UUID defaults are generated for application inserts. All records have
created_at and updated_at; ORM updates advance updated_at. SQLAlchemy Uuid maps
to native PostgreSQL UUID or SQLite-compatible storage. UTCDateTime normalizes
timezone-aware timestamps and restores UTC awareness after SQLite reads.
Follow-up inputs require an explicit timezone; visit date/time represent
Asia/Kolkata wall-clock values. Budgets serialize as decimal strings.

Indexes support leads by name, phone, status, location, and creation; visits by
lead/date and status/date/time; follow-ups by lead and status/due_date. Substring
search remains a simple parameterized case-insensitive SQL query, not a claimed
full-text search engine. Wildcards are escaped. Sort fields are allowlisted.

SQLite connections enable foreign keys. PostgreSQL uses the existing psycopg 3
driver, normal SQLAlchemy connection pooling, pre-ping, and a connect timeout.
Development/test can fall back to backend-relative SQLite; production rejects it.
The shared engine/session factory has no schema creation side effects.

## Migration strategy

Alembic reads environment configuration and imports all model metadata.
Revision 0001 freezes the initial three-table schema without importing live ORM
models. Alembic is the only schema creation strategy: no application create_all.
Autogeneration is supported, reviewed before applying; tests compare migrated
schema to current model metadata. Isolated tests exercise upgrade, downgrade,
re-upgrade, FK enforcement, and offline PostgreSQL DDL compilation.

## API and dashboard

All CRUD paths and query parameters are documented in README and Swagger.
Collections return items/total/page/page_size. Services validate parent existence
and prevent deleting a lead with visits or follow-ups; database RESTRICT also
protects against races or direct SQL writes. PATCH changes supplied fields only,
allows clearing nullable fields, and rejects null required fields.

Dashboard status counts come from grouped SQL queries. Upcoming visits use
current Indian date/time and Scheduled/Rescheduled statuses, then sort by local
date/time and UUID. Recent leads and upcoming visits are capped at five items;
counts cover all matching records. No activity log is invented.

## Tests

FastAPI TestClient exercises the API. Each database fixture upgrades an isolated
temporary SQLite database through Alembic and overrides the session dependency.
The test process sets an in-memory default before application imports, preventing
accidental access to development or production data. Tests cover persistence
across sessions, foreign keys, rollback, schema drift, CRUD, validation, dashboard
time boundaries, OpenAPI, CORS, and sanitized failures.


## Implemented Phase 3 MCP transport

app/mcp/server.py uses the official stable mcp 2.3.0 Server constructor-based
handlers and Streamable HTTP app. It runs separately from FastAPI at /mcp,
preserving the existing REST application and routes. The SDK owns its HTTP
session-manager lifespan; an outer lifespan disposes the process engine at
shutdown. JSON responses and stateless HTTP are enabled. No deprecated SSE
transport endpoint is configured.

The eight tools are organized in mcp/tools/leads.py, visits.py, followups.py.
ToolSpec registers each name, description, input schema, output schema, and
read/write annotation. Existing Pydantic create/update models and copied field
metadata provide flat MCP arguments while preserving validation rules and
explicit-null vs omitted-field behavior. The low-level SDK is used to control
exact schemas, structured results and isError without losing update semantics.

Every call executes on an AnyIO worker and owns a synchronous SessionLocal
session entirely within that worker. Adapters call existing services and serialize
through existing response models before closing the session. No REST HTTP
round trip, new database, or duplicated business query is introduced. Services
now accept a bounded explicit offset in their shared paginator, preserving
REST page/page_size and allowing arbitrary MCP limit/offset.

Results carry the same success/data/error envelope in text and structured
content; isError is true for failures. Validation omits submitted input/context.
Known service/DB errors map to sanitized codes, and unexpected errors log only
tool name and exception class. No driver text, stack trace, or environment value
is exposed through tools. List tools include only the existing entity responses
and parent UUIDs, avoiding extra contact data in visits/follow-ups.

TransportSecuritySettings keeps DNS-rebinding protection enabled with
MCP_ALLOWED_HOSTS and MCP_ALLOWED_ORIGINS from validated settings. Defaults are
loopback and exact local frontend/Inspector origins. These controls do not
authenticate clients or isolate workspaces. The standalone Uvicorn command binds
to 127.0.0.1. No authentication system was available, so none was added.

Protocol tests use the official Client with in-process protocol streams and
Streamable HTTP over ASGI; cross-transport tests verify committed data is visible
through REST and MCP. Temporary migrated databases prevent test data from
modifying development/production storage. A separate live two-process smoke check
uses one temporary database for both network services.

## External Claude and future hosting

Claude remains an external potential MCP client. A later approved phase must
configure and test its supported connector flow. There is no Claude connection,
Claude Desktop configuration, inference library/API, AI key, or deployment.
Authentication, per-workspace authorization, HTTPS, safe public Host/Origin
allowlists, and live PostgreSQL checks are required before public exposure.
See MCP_SETUP.md for setup, inspection and remaining constraints.

## Phase 5 verification architecture

backend/scripts/run_integration.py runs the full preserved pytest suite.
Without options it uses migrated temporary SQLite databases. --postgres-bin
creates a fresh local PostgreSQL cluster rather than accessing an existing
installation's data. tests/integration/conftest.py provisions an isolated schema
per PostgreSQL scenario, checks for idle-in-transaction sessions and drops only
its generated schema. The runner stops its own cluster in finally cleanup.

tests/integration/test_consistency.py uses actual FastAPI requests, the official
MCP Client and SQLAlchemy reads as an independent database oracle. It tests
bidirectional field equality, validation parity, exact decimal/UUID persistence,
the twelve dashboard counts, explicit timezone boundaries, migration drift,
upgrade/downgrade, FK protection and transaction recovery on both engines.

test_restart.py launches independent REST and MCP Uvicorn processes against one
test database, discovers all eight tool schemas over Streamable HTTP, commits
records, stops both processes, starts fresh processes and checks identical saved
records through both interfaces. The developer database is never used.

The existing browser runner additionally starts MCP. Playwright invokes
mcp_http_bridge.py via the backend Python interpreter for official-client HTTP
calls and direct database snapshots. integration.e2e.ts exercises the shared
database through REST, MCP and the existing UI, with an America/Los_Angeles
browser timezone to verify the explicit Asia/Kolkata contract. Browser test data
and all three servers are disposed after the run.

Security boundaries are unchanged: validated configuration and sanitized client
errors, exact CORS origin, SQLAlchemy parameters, explicit MCP Host/Origin
allowlists and local binding. These controls do not authenticate users or grant
workspace authorization. Production access control, HTTPS, least-privilege
database roles, observability, backup recovery and abuse controls require
separately approved work. Claude is not connected.

## Phase 6 local stdio transport

app/mcp/registration.py contains the single existing create_server factory and
TOOL_SPECS. HTTP reexports these names for compatibility. Tool adapters and their
schemas/business logic are unchanged; every transport gets a fresh Server instance.

app/mcp/stdio.py changes its process cwd to backend before database imports, then
uses the installed official SDK stdio_server and Server.run with initialization
options. Engine disposal is in finally; normal EOF/Ctrl+C stop cleanly. Logging
uses stderr. Startup failure reports an exception class without URL/driver details.
It does not start Uvicorn or create/migrate a database.

Desktop's example uses the existing absolute venv Python, -u -m app.mcp.stdio and
PYTHONPATH pointing at backend. No unsupported cwd key or database password is
needed. Backend-relative .env loads through existing Settings; process environment
overrides still win. REST, HTTP and stdio must share the same intended configuration.

The server instructions ask hosts to clarify ambiguity/missing details, avoid
invented IDs/values, clearly announce mutations and await actual tool success.
This guidance is not model-behavior enforcement or authorization.

New tests launch the exact sample command from an unrelated directory, compare
all eight complete tool definitions across stdio/HTTP/in-process connections,
exercise real database workflows and reconnect after shutdown on SQLite and live
PostgreSQL. Browser tests independently verify stdio-written records through REST
and the existing pages. Unit lifecycle tests supplement actual EOF/startup checks.
No business HTTP response is mocked for the successful workflows.

Actual Claude Desktop connection remains unverified because the app was not
detected. No global Claude settings were changed. Public HTTP remains blocked on
authentication/workspace access protection; see CLAUDE_DESKTOP_SETUP.md.

## Account architecture — 13 December 2026

Revision 0002 preserves CRM records and adds User, AuthSession, AuthThrottle and
nullable Lead.owner_id. Children inherit ownership through the parent lead.
API dependencies resolve a live cookie session, then set the request's Session
actor. Shared services explicitly scope every list/detail/statistics/write to
that actor; cross-account IDs return 404. Client-supplied owner_id is forbidden.

Argon2id hashes protect passwords. Random 256-bit tokens are stored only as SHA-256
hashes, carry server-side expiry/kind and are revocable. Web cookies are HttpOnly,
SameSite=Lax, Secure in production and expire after 12 hours. Logout revokes all
sessions/tokens for the account. Exact-origin write checks and no-store responses
complement authenticated account ownership.

MCP uses the same services. HTTP authenticates a private account token on each
request and propagates identity to the worker context. Stdio resolves its private
MCP_TOKEN on each call. Web tokens cannot act as MCP tokens. Injected test factories
provide controlled actors only inside isolated tests; production SessionLocal has
no pre-authorized actor.

React AuthProvider checks /api/auth/me, protects existing routes and clears query
caches on account changes. Login/register honor an internal return URL. Passwords
and session tokens are not persisted in localStorage. Settings can issue/revoke
a private MCP token; it is displayed only in current component memory.
