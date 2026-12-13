# Phase 5 baseline — 11 December 2026

Recorded before application or test changes, in D:\VisitFlow.

| Check | Actual result |
| --- | --- |
| Backend dependency consistency | pip check: No broken requirements found |
| Existing backend suite | 131 passed in 28.31 seconds; no failures/skips |
| Frontend TypeScript | npm run typecheck passed |
| Frontend production bundle | npm run build passed; Vite 8.4.2, 2,844 modules |
| Existing real Chrome suite | 10 passed, zero skipped/unexpected/flaky, 92.87 seconds |
| PostgreSQL availability | Existing PostgreSQL service running; local binaries report 17.11 |

The existing tests cover all five frontend pages, real API CRUD, search/filter/
pagination, dialogs, responsive behavior, loading/error/empty states, REST/MCP
validation, schema migrations, and SQLite persistence. Live PostgreSQL was not
claimed by earlier phases; it is an explicit Phase 5 verification task.

The source and local SQLite hashes were captured before changes. A source-only
backup is stored with the chat's local working evidence; dependencies, real .env,
and database content were not copied into it.

Inspection found inconsistent REST startup ports (8000 in the older README
section, 8001 in the configured frontend), and seven backspace control characters
in README/MCP_SETUP Windows paths. These documentation defects will be corrected.
No incomplete Phase 4 business functionality was reproduced by the baseline.

Authentication, authorization, workspace isolation and MCP access protection
remain deliberately unimplemented; the existing app is local and unauthenticated.
Claude is not connected. Phase 5 does not authorize deployment or Phase 6.
