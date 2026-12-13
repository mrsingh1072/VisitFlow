# VisitFlow Phase 5 integration report

Completed in **D:\VisitFlow**, 11 December 2026 (Asia/Kolkata). Scope: integration and system validation only. No business feature, UI redesign, authentication, deployment, Claude connection or Phase 6 work was added.

## 1. Baseline checks

The existing project, README, architecture/plan/MCP/Phase 4 documentation, models, schemas, migrations, database configuration, services, routes, MCP adapters and frontend API/hooks/pages/tests were inspected before changes. Existing useful files were preserved.

| Baseline check | Observed result |
| --- | --- |
| Backend dependencies | pip check passed: no broken requirements |
| Existing pytest suite | 131 passed in 28.31 s; no failures or skips |
| Frontend TypeScript | Passed |
| Frontend production build | Passed; Vite 8.4.2, 2,844 modules |
| Existing real Chrome suite | 10 passed, no skips/failures/flaky tests, 92.87 s |
| Local PostgreSQL availability | PostgreSQL service running; binaries version 17.11 |

No incomplete Phase 4 business behavior was reproduced. Live PostgreSQL verification was an earlier limitation, addressed here. Seven corrupted Windows-path characters and inconsistent README REST ports were identified. The baseline is also recorded in docs/PHASE_5_BASELINE.md.

## 2. Final backend checks

**165 tests passed in 44.26 s**, zero failures, errors or skips. JUnit reports 44.142 s for the test-suite body.

| Group | Passed |
| --- | ---: |
| Preserved existing tests | 131 |
| New SQLite integration cases | 17 |
| New live PostgreSQL integration cases | 17 |
| Total | 165 |

The existing 131 include **43 MCP tests** and 88 other backend tests. New cases cover real REST requests, official SDK calls, direct database reads, migrations and server restarts. Failure injection in the existing suite remains supplementary error-path coverage; successful integration workflows use real databases and real business responses.

The final dependency consistency check also passed. No dependency or lockfile was changed.

## 3. Architecture and REST checks

The five existing frontend pages load through the existing router. The client uses the configured backend URL; no mock records, fake dashboard data or localStorage database was found in application source.

FastAPI starts independently; /health, /docs and /openapi.json work. Lead, visit and follow-up list/create/detail/PATCH/delete routes and dashboard statistics are exercised. Successful writes commit before responses; unrelated fields survive partial updates. UI actions refresh the relevant data and report actual backend errors.

Database /health semantics remain **process liveness**, not readiness. Tables are created by Alembic, not application startup.

Both REST and MCP use the same configured DATABASE_URL, SQLAlchemy models, session factory, validation and service layer. They run as separate processes. Tests explicitly pass the same disposable database URL to both.

## 4. REST/MCP consistency checks

| Workflow | Verified result |
| --- | --- |
| A: MCP create → REST → frontend | UUID, every supplied lead field and complete serialized REST/MCP record agree; real Leads page/details show the record. |
| B: REST create → MCP | Same UUID and full field/timestamp equality. |
| C: MCP update → REST | Committed status/budget changes visible; omitted fields preserved. |
| D: REST update → MCP | Notes, bedrooms and source updates persist and appear through MCP and browser reload. |
| E: Visits | MCP scheduling visible through REST/UI; REST updates visible through MCP; MCP update_visit also verified. Date/time change triggers Rescheduled. |
| F: Follow-ups | MCP creation visible through REST; REST completion visible through list_followups; aware due timestamp matches exactly. |
| G: Dashboard | Mixed-interface records checked against direct SQLAlchemy row reads: all 12 counts agree with REST; all six displayed frontend KPI cards agree. Recent-lead UUIDs and upcoming-visit links also agree. |

The dashboard fixture contains five lead statuses, all four visit statuses and all three follow-up statuses. The tests compare counts from raw database rows rather than calling the dashboard service to construct the oracle. Existing tests additionally verify Indian midnight boundaries and the five-item list limits independently from totals.

Invalid UUIDs, missing required fields, bad email/budget/status/date/time, naive or numeric due dates, missing parents/records, dependent-lead deletion conflicts, empty searches, SQL-like literal searches, pagination caps and invalid pagination are covered. REST and MCP share meaningful error codes; validation failures do not write rows.

Repeated PATCH does not insert duplicates. Deleting an already deleted record returns 404. Repeated POST intentionally creates separate UUIDs: shared contact details are valid enquiries, and POST currently has **no idempotency-key contract**. No uniqueness or deduplication feature was invented.

## 5. MCP protocol checks

The official Python MCP SDK **2.3.0 Client** initializes the server, discovers all eight tools and invokes them over real loopback **Streamable HTTP**. Tool schemas are checked with JSON Schema validation. Existing tests also verify required fields, allowed arguments, read/write annotations, unknown tools, error propagation, text/structured-content equivalence, correct isError and session close/rollback behavior.

Tools: create_lead, list_leads, update_lead, schedule_visit, list_visits, update_visit, create_followup, list_followups.

Default documented endpoint: **http://127.0.0.1:8002/mcp**. Tests choose available loopback ports with the same /mcp path. JSON responses and stateless HTTP remain enabled; there is no deprecated SSE endpoint. The SDK owns protocol lifespan cleanup, and application shutdown disposes its engine.

Host/Origin rejection is covered by the existing suite. A connected Claude client was **not** tested or configured.

## 6. Date, time and timezone checks

The existing contract is unchanged:

- Visit date/time are **Asia/Kolkata wall-clock values**, stored as date/time without a timezone suffix.
- Follow-up due_date requires an explicit offset and is stored/returned in UTC.
- Frontend forms and display explicitly use IST independently of browser timezone.

The new desktop and mobile browser cases run with **America/Los_Angeles** as their timezone:

| Input/action | Verified saved/reloaded result |
| --- | --- |
| MCP follow-up: 2027-01-01T00:05:30+05:30 | REST/MCP return 2026-12-31T18:35:30Z; UI shows 1 Jan 2027, 12:05 am IST. |
| Notes-only edit of that follow-up | Stored seconds remain :30; minute-precision input does not silently overwrite the timestamp. |
| Browser input: 2099-01-01 00:10 IST | Saved as 2098-12-31T18:40:00Z; reload shows 1 Jan 2099, 12:10 am IST and edit prefill 00:10. |
| Browser edit: 2099-01-01 23:55 IST | Saved as 2099-01-01T18:25:00Z; reload/prefill show 23:55 IST. |
| Visit: 2099-01-01, 00:05:30 | REST/MCP preserve both fields; UI shows 1 Jan, 12:05 am IST; edit retains seconds, and notes-only save/reload preserves time/status. |

No application timezone inconsistency was reproduced; no date contract or application implementation was changed.

## 7. Final frontend checks

**14 real Chrome tests passed in 161.68 s**: the preserved ten plus four new integration cases, covering desktop and mobile. Zero failures, skips, flaky tests or reported browser errors. The final run includes explicit site-visit time preservation as well as follow-up round trips.

The preserved ten tests exercise all five pages, lead/visit/follow-up CRUD, relationships and deletion conflicts, searches/filters/sorting/pagination, form validation, actual mutation confirmation, loading/empty/error recovery, refresh persistence and responsive behavior. Four added cases cover cross-interface/database consistency and explicit IST round trips on desktop/mobile.

Requests delayed or aborted in the existing state-recovery tests still use the actual backend; no mocked business dataset replaces successful integration responses. The isolated runner owns REST, MCP and Vite processes and a migrated temporary SQLite file.

Final npm run typecheck and npm run build passed. Build: Vite 8.4.2, 2,844 modules, 1.76 s. Runtime application source and generated asset identities are unchanged.

## 8. Database and migration checks

**SQLite: tested. PostgreSQL 17.11: tested live.**

A NEW PostgreSQL cluster was initialized under the Windows temporary directory, bound only to 127.0.0.1 on an available port. It used a disposable test role/database and a fresh UUID-named schema per integration case. Trust authentication and disabled fsync were limited to this throwaway test cluster; these are not production settings. No connection to the existing PostgreSQL service's business databases was needed.

Both engines passed:

- Fresh Alembic upgrade from zero to revision 0001.
- Reapplying upgrade to an existing populated database without losing rows.
- Migrated-schema/model comparison and alembic check.
- Required indexes and restrictive foreign keys.
- Orphan rejection, dependent-parent deletion protection and relationship reads.
- Failed-transaction rollback and subsequent session recovery.
- Disposable downgrade/re-upgrade.
- Creation of lead, visit and follow-up records followed by stopping BOTH actual server processes, starting fresh REST/MCP processes, and reading identical saved records through both interfaces.

PostgreSQL scenarios also check that no idle-in-transaction session remains after requests. Session context managers and engine cleanup are preserved. The runner stopped its own PostgreSQL cluster successfully. The existing Windows PostgreSQL service remained running. The normal backend/visitflow.db hash is unchanged.

There is only one existing migration. Multi-revision migration history, large production upgrades, production backups, concurrent workloads and remote database/TLS credentials were not simulated.

## 9. Security and configuration review

| Area | Review and test evidence |
| --- | --- |
| CORS | One exact configured frontend origin; explicit mutation methods; credentials disabled; untrusted origin rejection tested. CORS is not authorization. |
| Environment | Backend-relative .env, environment overrides, validated APP_ENV/database driver and production PostgreSQL requirement; no real environment contents copied into reports. |
| Secrets/public config | Example credentials remain blank. VITE_ variables are public; the client rejects credentials/query/fragment in its API URL and sends credentials: omit. No AI keys/SDKs added. |
| Database URLs | PostgreSQL driver normalization retained; SQLite fallback only for development/test. URLs/driver exceptions are not returned in error bodies. |
| SQL safety | SQLAlchemy-bound queries, escaped literal substring searches and allowlisted sorting; SQL-like input tested as data. Test-only DDL uses generated UUID schema names. |
| Validation/errors | Pydantic constraints retained, bounded pagination, sanitized error envelopes, no submitted-input/context echo, MCP isError propagation. Existing error-path tests cover driver/SQL redaction. |
| MCP exposure | Loopback launch, SDK DNS-rebinding protection and explicit Host/Origin allowlists retained and tested. These are not identity or permission controls. |

**Public multi-user production use remains blocked** until authentication, workspace isolation, authorization on every REST/MCP read/write and MCP access protection are implemented and verified. No fake login or access control was added.

Before deployment also verify HTTPS, least-privilege production roles/secret storage, exact public Host/Origin settings, rate/body/resource limits, secure logging/auditing, monitoring, backup/restore and operational readiness. This phase was not a penetration test or dependency vulnerability certification. Unexpected framework/server logs and production logging policy need operational review. A connection timeout and /health alone do not prove database readiness.

## 10. Files and fixes

Created:

- backend/scripts/run_integration.py
- backend/tests/integration/conftest.py
- backend/tests/integration/test_consistency.py
- backend/tests/integration/test_restart.py
- backend/tests/integration/mcp_http_bridge.py
- frontend/tests/integration.e2e.ts
- docs/PHASE_5_BASELINE.md
- docs/PHASE_5_INTEGRATION_REPORT.md

Modified:

- frontend/scripts/run_e2e.py — starts isolated MCP alongside REST/Vite and supplies the official-client helper configuration.
- .gitignore — ignores generated integration test-results folders.
- README.md, docs/ARCHITECTURE.md, docs/DEVELOPMENT_PLAN.md, docs/MCP_SETUP.md — Phase 5 results, testing/security boundaries and exact commands.

Fixed seven backspace control characters in README/MCP_SETUP Windows paths. Standardized README REST startup and health/docs URLs to **8001**, matching the frontend default.

Hash audit: **no existing file removed**. Existing application source, migrations, all original test files, dependency manifests/lockfiles, environment examples and local SQLite database are unchanged. No genuine business-code defect was reproduced. New automation strengthens verification without replacing working components.

## 11. Exact Windows PowerShell commands

Use the existing dependencies. For a fresh checkout only, install backend requirements-lock.txt into .venv and run npm ci in frontend. Preserve existing private .env files; do not overwrite them.

Terminal 1 — migrate and run REST:

~~~powershell
Set-Location 'D:\VisitFlow\backend'
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8001
~~~

Terminal 2 — MCP, using the SAME backend database environment:

~~~powershell
Set-Location 'D:\VisitFlow\backend'
.\.venv\Scripts\python.exe -m uvicorn app.mcp.server:app --host 127.0.0.1 --port 8002
~~~

Terminal 3 — frontend:

~~~powershell
Set-Location 'D:\VisitFlow\frontend'
npm run dev -- --host localhost --port 5173 --strictPort
~~~

Frontend: http://localhost:5173  
REST health: http://localhost:8001/health  
Swagger: http://localhost:8001/docs  
MCP: http://127.0.0.1:8002/mcp

Defaults already align: VITE_API_BASE_URL=http://localhost:8001 and FRONTEND_URL=http://localhost:5173. If overriding ports/origins, update both settings consistently and restart the relevant process. For PostgreSQL, privately configure the SAME DATABASE_URL for the migration, REST and MCP; no credential belongs in VITE_ variables. Ctrl+C stops each development server.

Verification commands:

~~~powershell
Set-Location 'D:\VisitFlow\backend'
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe scripts\run_integration.py --postgres-bin 'D:\PostgreSQL\17\bin'
~~~

The second command runs all 165 cases with a new disposable cluster. If local PostgreSQL binaries are unavailable, omit --postgres-bin to run 148 SQLite cases; the runner explicitly reports that live PostgreSQL is not being tested. Plain pytest -q also uses SQLite unless launched by the isolated PostgreSQL runner.

~~~powershell
Set-Location 'D:\VisitFlow\frontend'
npm run typecheck
npm run build
npm run test:e2e
~~~

The browser runner requires installed Chrome, Node and Python. It creates/cleans temporary test data and starts only its own loopback servers; it does not seed the normal application.

Read-only MCP discovery against the running local MCP process:

~~~powershell
Set-Location 'D:\VisitFlow\backend'
.\.venv\Scripts\python.exe scripts\inspect_mcp.py --url http://127.0.0.1:8002/mcp --json
~~~

## 12. Readiness and remaining limits

**Ready to begin a separately approved Phase 6 on the validated local integration foundation. Phase 6 has not begun.**

Public production readiness is **not** established. Authentication, workspace authorization/isolation and MCP access protection remain required. Remote hosting, public TLS/proxy configuration, production-scale concurrency, deployment recovery and an external Claude workflow were not tested. The existing developer database and PostgreSQL service were preserved.

Confirm the exact Phase 6 brief before adding any such work. No Claude Desktop configuration, external AI API, payment functionality or deployment was performed.

