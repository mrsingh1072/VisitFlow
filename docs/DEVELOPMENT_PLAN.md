# VisitFlow development plan

## Completed Phase 1 — Foundation
Project structure, React/Vite/Tailwind, design tokens, FastAPI health and settings.

## Completed Phase 2 — Database and backend
Typed models, Alembic migrations, validation, services, REST CRUD, real statistics
and isolated tests. Historical results are in PHASE_2_CHECKS.md.

## Completed Phase 3 — MCP server
Official SDK, eight tools, Streamable HTTP, shared services/database and protocol
tests. Claude is not connected. See MCP_SETUP.md and PHASE_3_CHECKS.md.

## Completed Phase 4 — Complete frontend
Responsive application shell and five business pages, real-data dashboard charts,
lead CRUD/details/search/filter/sort/pagination, visit scheduling/rescheduling,
follow-up creation/completion/cancellation, honest settings, shared feedback,
validation, loading/error/empty states, and real browser integration tests.
No backend/MCP implementation is changed. PHASE_4_CHECKS.md records actual
verification, preservation evidence, limitations and the file inventory.

## Completed Phase 5 — Integration and system validation

Preserved the existing app and tests. Added cross-interface database, validation,
timezone, migration and real process-restart checks on disposable SQLite and
PostgreSQL 17.11; expanded real Chrome desktop/mobile checks using official MCP
HTTP calls and a direct database oracle. Corrected documented Windows paths and
aligned REST startup instructions with port 8001.

See PHASE_5_BASELINE.md and PHASE_5_INTEGRATION_REPORT.md for measured results,
security review, tested/untested boundaries and exact verification commands.

## Phase 6 — Implementation and automated verification complete; manual host check pending

Local stdio entry point, shared HTTP/stdio registration, exact Desktop sample,
read-only discovery/connectivity diagnostic and real isolated regression tests.
No tool adapter, business REST endpoint or frontend feature was replaced.
Actual Claude Desktop was not detected, so its connection and natural-language
workflows remain pending. No global configuration was changed. See
CLAUDE_DESKTOP_SETUP.md and PHASE_6_CLAUDE_CONNECTION_REPORT.md.

## Phase 7 — Not started

Await explicit user approval and the exact brief. First install/launch Desktop,
manually merge the reviewed configuration and verify real Claude tool calls,
ambiguity handling, required-field clarification and REST/frontend persistence.
Do not treat automated SDK calls as proof of Claude model behavior.

Any future public connector requires separately approved secure hosting,
authentication, workspace isolation and authorization, MCP access protection,
HTTPS, explicit production Host/Origin configuration, private least-privilege
database credentials, backup/recovery and operational controls. No inference API
belongs inside VisitFlow.

## Additional account work explicitly requested — 13 December 2026

Implemented registration, email/password login, durable logout, private account
ownership, protected routes, authenticated profile and revocable MCP tokens.
Existing CRM behavior and tests are retained behind real authenticated fixtures.
See ACCOUNTS_AND_SECURITY.md and FINAL_HANDOFF.md for current setup and evidence.

Actual Desktop A–C and creation calls were observed. The vague follow-up time
check failed, and stronger guidance was added; a fresh manual model-behavior
check remains pending. Automated protocol checks must not be presented as proof
that Claude always clarifies. No public deployment or unrelated integration is
included in the current request.
