# VisitFlow Phase 6 — local Claude connection readiness

11 December 2026, Asia/Kolkata. Project: **D:\VisitFlow**.

**Implementation and automated verification are complete. Actual Claude Desktop
connection and natural-language workflows remain pending.** Claude Desktop was
not detected in running processes, standard installation/configuration folders,
Windows app packages or uninstall registrations. No global Claude settings were
created or changed. No actual Claude tool call or connection screenshot is claimed.

## 1. Inspection and baseline

Reviewed the Phase 5 report, MCP setup, registration/handlers for all eight tools,
session/configuration code, shared services and installed SDK APIs. Verified
D:\VisitFlow\backend\.venv\Scripts\python.exe exists. Phase 5 passed 165 backend
and 14 real-browser cases; its zero-failure/skip results allowed Phase 6 to proceed.

The official MCP SDK 2.3.0 already supplies stdio_server,
Server.create_initialization_options, Server.run and Client(StdioServerParameters).
No dependency upgrade, new AI SDK or additional model key was needed.

A source baseline and hashes were saved before edits. Existing private .env
contents were not copied into the backup or report.

## 2. Local transport implementation

- app/mcp/registration.py contains the single existing TOOL_SPECS registry and
  create_server factory, moved from the HTTP entry point. Each transport creates
  its own Server instance from that same factory.
- app/mcp/stdio.py uses the installed official SDK's stdio transport and server
  run loop. stdout is MCP protocol only; diagnostic logging uses stderr.
- The launcher sets its own cwd to backend before importing database settings,
  reuses existing SessionLocal and private configuration, and disposes the engine
  in finally. It creates no tables and does not start an HTTP listener.
- Startup failures return a nonzero exit and sanitized exception-class diagnostic.
  Normal stdin EOF returns successfully with no stdout banner. Ctrl+C is handled.
- app/mcp/server.py retains Streamable HTTP, its security settings/lifespan and
  compatibility exports of TOOL_SPECS/create_server.
- The shared host instructions now explicitly ask for clarification of ambiguous
  IDs/missing facts, clear communication of mutations, respect for tool errors and
  confirmation only after success. These instructions are guidance; an external
  model's compliance cannot be certified without actual host testing.

No tool implementation, business service, REST endpoint or frontend feature was
replaced. The exact eight tools and their argument descriptions/schemas remain:

create_lead, list_leads, update_lead, schedule_visit, list_visits, update_visit,
create_followup, list_followups.

## 3. Automated backend checks

**172 passed in 124.43 seconds**, zero errors/failures/skips. JUnit records
124.320 seconds for the suite body. This preserves every Phase 5 test.

| Test group | Passed |
| --- | ---: |
| Existing pre-Phase-5 backend suite, including 43 MCP tests | 131 |
| Phase 5 SQLite integration | 17 |
| Phase 5 live PostgreSQL integration | 17 |
| New real stdio/HTTP workflow case on SQLite | 1 |
| New real stdio/HTTP workflow case on PostgreSQL | 1 |
| New EOF, sanitized startup, disposal and read-only CLI cases | 5 |
| Total | 172 |

The exact sample Desktop executable/arguments were launched from an unrelated
temporary directory. Official clients initialized stdio and real Streamable HTTP,
discovered all eight tools, and compared their complete tool definitions against
each other and the shared in-process factory. Required and optional fields,
descriptions, JSON Schema structure, known update constraints and read/write
metadata are retained; the existing schema/validation tests still pass.

Tests invoke every tool against migrated disposable databases. Invalid UUID,
missing input, impossible visit date and naive follow-up datetime produce real
tool errors; subsequent reads remain usable without invalid inserts. Existing
tests retain broader validation/error privacy/session rollback coverage.

EOF startup/shutdown is verified with an actual child process. Additional unit
tests verify engine disposal on successful run and transport exception. The
read-only CLI is executed as a subprocess and proves successful discovery and
an actual list_leads read without inserting records or printing record contents.

## 4. Streamable HTTP checks

The existing **/mcp** endpoint remains stateless Streamable HTTP with JSON
responses and enabled Host/Origin/DNS-rebinding protection.

Default documented local endpoint: **http://127.0.0.1:8002/mcp**. Automated
servers use available loopback ports with this same path. Tests compare HTTP
discovery to stdio, invoke HTTP tools, verify restrictive transport configuration,
and run all preserved Phase 3/5 protocol and restart tests.

REST remains on the documented local port 8001. HTTP and stdio use the same
validation, service operations and configured database, without a REST proxy or
a second independent database implementation.

## 5. Workflow results: automated versus actual Claude

The following are **official SDK tool invocations**, not natural-language
inference or Claude chat executions.

| Workflow | Automated result | Actual Claude Desktop |
| --- | --- | --- |
| A: Create Rahul Sharma, 2 bedrooms, apartment, Vijayawada, budget 5000000, Interested | Passed on SQLite/PostgreSQL; actual UUID/full fields match REST. Browser cases show the saved record on desktop/mobile. | Pending |
| B: Interested leads in Vijayawada | Actual matching records returned by list_leads; filters and pagination schemas retained. | Pending |
| C: Update Rahul to Contacted | update_lead persists; REST and UI agree. REST edits are also visible through stdio. | Pending |
| D: Schedule a visit | schedule_visit persists date/time/parent UUID; REST and dashboard show it. update_visit/list_visits also exercised. | Pending |
| E: Create a follow-up | Explicit supplied IST due time saves as UTC; REST/list_followups/UI agree. | Pending |
| F: Read scheduled visits | Actual records returned by list_visits and verified by UUID/status. The existing dashboard tests check true upcoming calculations. | Pending |

Automated fixtures use explicit future dates in **2099** to remain independent
of the date of execution. They do not claim to parse the user's example date
or infer what tomorrow means.

The manual A–F prompts are documented in CLAUDE_DESKTOP_SETUP.md. Based on the
current date, 12 December 2026 is tomorrow; users running later must adjust it.
For a vague follow-up prompt, Claude must first ask for a due time. If several
Rahul Sharma records match, it must clarify rather than guess an ID. Scheduling
also needs a sufficiently identified property name/location.

list_visits has exact-date/status/lead filters, not an upcoming-range argument.
A host must paginate actual Scheduled/Rescheduled records and apply the current
IST date/time comparison. It must not describe all scheduled historical records
as upcoming. Actual Claude clarification, approval handling and such filtering
are **not yet verified**.

## 6. Database persistence and safety

The new tests verify equality across stdio, REST and HTTP using real SQLite and
a separately initialized **PostgreSQL 17.11** cluster. The existing production/
development PostgreSQL service is not used for fixture data.

Each new live PostgreSQL case uses an isolated UUID schema in the disposable
cluster. The test role/database and loopback random port belong only to that
cluster. The runner stops/removes its own cluster; the ordinary PostgreSQL
Windows service remains running.

Lead, visit and follow-up records remain after the first stdio child and both
HTTP processes stop; a new stdio process reads identical saved records. Direct
SQLAlchemy checks confirm status, wall-clock visit time and aware UTC due_date.
The existing Phase 5 tests also restart actual REST/MCP HTTP processes and verify
full persistence, migrations, restrictive foreign keys, transaction rollback and
session handling. PostgreSQL teardown checks no idle-in-transaction session.

The normal backend/visitflow.db hash is unchanged. No test used ordinary business
data. Final process audit found **zero remaining disposable PostgreSQL or stdio
processes**.

## 7. Frontend and quality regression checks

**16 real Chrome tests passed in 243.48 seconds**, zero failures/skips/flaky
results or unexpected browser errors: all 14 preserved Phase 5 cases plus two
new stdio browser cases, desktop and mobile.

The new cases use the exact sample command through the official SDK, then read
the same saved records through REST and the existing UI. They verify lead
creation/update, dashboard upcoming visits, follow-up persistence and IST display
after reload. These are real frontend screenshots of disposable test records,
not screenshots of a Claude connection.

The preserved suite covers all five pages, CRUD, relationships, filters/search/
pagination, validation, loading/error/empty states, mutation confirmation and
responsive layouts. No fake business responses were introduced.

| Quality check | Result |
| --- | --- |
| npm run typecheck | Passed |
| npm run build | Passed, Vite 8.4.2, 2,844 modules, 1.44 seconds |
| pip check | Passed: no broken requirements |

## 8. Files created and modified

Created:

- backend/app/mcp/registration.py
- backend/app/mcp/stdio.py
- backend/tests/integration/test_stdio.py
- backend/tests/integration/stdio_browser_bridge.py
- frontend/tests/stdio.e2e.ts
- docs/CLAUDE_DESKTOP_SETUP.md
- docs/claude_desktop_config.example.json
- docs/PHASE_6_CLAUDE_CONNECTION_REPORT.md

Modified:

- backend/app/mcp/server.py — imports/reexports shared registration; preserves
  existing HTTP configuration/lifespan.
- backend/scripts/inspect_mcp.py — adds --transport stdio and optional read-only
  --check-db while retaining the existing HTTP default.
- README.md
- docs/ARCHITECTURE.md
- docs/DEVELOPMENT_PLAN.md
- docs/MCP_SETUP.md

Hash audit: **no existing file deleted**. Original tests, REST code, services,
models, schemas, database configuration, migrations, frontend application source,
dependency/lockfiles and normal SQLite data are unchanged. No global Claude
settings were modified; no existing MCP server configuration was overwritten.

## 9. Exact Desktop configuration and manual steps

Full instructions: [CLAUDE_DESKTOP_SETUP.md](CLAUDE_DESKTOP_SETUP.md).
Example: [claude_desktop_config.example.json](claude_desktop_config.example.json).

The Windows example launches the verified venv using:

~~~json
{
  "mcpServers": {
    "VisitFlow": {
      "command": "D:\\VisitFlow\\backend\\.venv\\Scripts\\python.exe",
      "args": ["-u", "-m", "app.mcp.stdio"],
      "env": {
        "PYTHONPATH": "D:\\VisitFlow\\backend"
      }
    }
  }
}
~~~

Manually back up %APPDATA%\Claude\claude_desktop_config.json if it exists, merge
only the VisitFlow entry into its existing mcpServers object, preserve all other
settings/servers, then fully quit/reopen Desktop and inspect available tools.
The official SDK documents that Windows config path and restart behavior.
[Official host setup](https://github.com/modelcontextprotocol/python-sdk/blob/main/docs/get-started/real-host.md)

The sample contains no password or DATABASE_URL. The stdio process loads the
existing backend-relative private .env; environment overrides still take
precedence. Terminal-only overrides may not be inherited by Desktop. All
processes must use the same intended database configuration. PYTHONPATH ensures
module discovery without relying on Desktop's working directory; the launcher
normalizes its own cwd. No undocumented Desktop cwd field is required.

The guide includes backup/merge/JSON-validation commands, restart/tool checks,
startup diagnostics, database probes and actual manual workflow evidence to
capture. No automatic global installation command was run.

## 10. Exact local startup and verification commands

Migrate and run REST in terminal 1:

~~~powershell
Set-Location 'D:\VisitFlow\backend'
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8001
~~~

Optional HTTP MCP in terminal 2, with the SAME private database environment:

~~~powershell
Set-Location 'D:\VisitFlow\backend'
.\.venv\Scripts\python.exe -m uvicorn app.mcp.server:app --host 127.0.0.1 --port 8002
~~~

Frontend in terminal 3:

~~~powershell
Set-Location 'D:\VisitFlow\frontend'
npm run dev -- --host localhost --port 5173 --strictPort
~~~

Open http://localhost:5173; Swagger http://localhost:8001/docs.
Desktop itself starts the stdio child; no manually running HTTP MCP is required
for its local connection. For direct stdio diagnostics:

~~~powershell
$env:PYTHONPATH = 'D:\VisitFlow\backend'
& 'D:\VisitFlow\backend\.venv\Scripts\python.exe' -u -m app.mcp.stdio
~~~

That launcher waits for protocol input. Ctrl+C stops it. Do not type ordinary
chat text into the protocol input.

Read-only stdio discovery/database connectivity:

~~~powershell
Set-Location 'D:\VisitFlow\backend'
.\.venv\Scripts\python.exe scripts\inspect_mcp.py --transport stdio --check-db
.\.venv\Scripts\python.exe scripts\inspect_mcp.py --transport stdio --json
~~~

The database check reads at most one lead and omits contact contents from output.
Tools discovery alone is not proof of database readiness.

Full regression commands:

~~~powershell
Set-Location 'D:\VisitFlow\backend'
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe scripts\run_integration.py --postgres-bin 'D:\PostgreSQL\17\bin'
Set-Location 'D:\VisitFlow\frontend'
npm run typecheck
npm run build
npm run test:e2e
~~~

Omitting --postgres-bin explicitly runs SQLite-only checks (154 cases), not the
18 live PostgreSQL cases. The browser runner uses an isolated migrated temporary
SQLite database and its own REST/MCP/Vite processes. Installed Chrome is required.

## 11. Security and future remote readiness

Local stdio runs with the user's OS permissions and existing private backend
configuration. No credentials are tool inputs/results or public frontend config.
The local server is unauthenticated and has no workspace/record authorization;
do not grant an untrusted local host access to sensitive records.

The remote endpoint path remains /mcp, using Streamable HTTP. No public URL,
tunnel, deployment or new authentication system was created. A future connector
requires reachable HTTPS, proper MCP authentication/access protection,
user/workspace isolation and authorization on every read/write, private
least-privilege PostgreSQL settings, production Host/Origin allowlists and
operational limits/logging/recovery. CORS is not authorization. No shared
production password was invented.

Remote connectors originate from Anthropic infrastructure, so localhost cannot
serve as their remote URL. Hosting, authorization compatibility, reachability
and the actual connector workflow must be tested after separately approved
deployment. [Official remote connector guidance](https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp)

Backend variables remain APP_ENV, DATABASE_URL, FRONTEND_URL, MCP_ALLOWED_HOSTS,
MCP_ALLOWED_ORIGINS and the unused reserved SECRET_KEY. Production settings do
not enable authentication. See the setup guide for future hosting prerequisites.

## 12. Remaining work and Phase 7 boundary

Manual Phase 6 verification remains:

1. Install/open available Claude Desktop.
2. Back up and manually merge the reviewed example into its configuration.
3. Restart Desktop and confirm all eight tools.
4. Run the A–F prompts with safe isolated data; capture actual tool calls, UUIDs,
   ambiguity/missing-field behavior, REST/UI evidence and restart persistence.
5. Record the actual observed results before claiming Claude is connected.

Automated MCP tests cannot certify a model's natural-language interpretation or
approval behavior. No actual Claude screenshot was fabricated. There are no
Claude/Anthropic API calls, OpenAI calls, external AI API keys, payments or
unrelated features.

**Phase 7 has not started.** Its scope and approval are required before any
further phase work. Public deployment remains blocked by the documented access
control and operational requirements.

