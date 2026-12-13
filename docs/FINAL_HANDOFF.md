# VisitFlow final handoff

13 December 2026 · Project: D:\VisitFlow · Local account release 1.0.0

## Delivered

VisitFlow now supports real account registration, email/password login and logout.
Passwords use Argon2id; browser sessions use HttpOnly cookies, expiry and durable
server-side revocation. Every account has private leads, visits, follow-ups and
dashboard totals. Account changes clear browser caches. Unauthorized record IDs
cannot expose another account's records.

The existing dashboard, Leads, Visits, Follow-ups and Settings pages, forms,
filters and IST scheduling remain. Settings shows the signed-in profile and
allows creation/revocation of private MCP tokens. Both MCP transports enforce
account ownership; browser sessions cannot substitute for MCP tokens.
Logging out revokes all of that account's browser sessions and MCP tokens.

## Start using it

The local frontend and backend were started and checked at handoff:

- Create your own account: http://localhost:5173/register
- Sign in later: http://localhost:5173/login
- API documentation: http://localhost:8001/docs

No default account or shared password was created. Docker is optional; it is not
needed for this local setup. The running development processes last only while
this computer/session keeps them alive. Restart instructions, configuration,
account API and maintenance steps are in `docs/ACCOUNTS_AND_SECURITY.md`.

## Verification results

| Check | Actual result |
| --- | --- |
| Backend, SQLite and disposable PostgreSQL | 186 passed; 0 failed/errors/skipped; 248.326 seconds |
| Real Chrome desktop/mobile workflows | 20 passed; 0 failed/skipped/flaky; 307.205 seconds |
| TypeScript | Passed |
| Production frontend build | Passed |
| Python dependency consistency | Passed |
| npm dependency audit | 0 vulnerabilities reported |
| Final local smoke check | Health 200, registration 200, unauthenticated profile 401 |

Coverage includes real registration/login/logout, wrong passwords, cookie replay,
expired sessions, persistent login throttling, cross-account access, dashboard
isolation, cache clearing, MCP token issuance/revocation and both authenticated
MCP transports. Existing business validation and persistence checks remain.
The tests use disposable databases and temporary accounts. The registration page
was also observed in the running local app; desktop/mobile screenshots were
visually checked.

## Data preservation

No baseline project files were removed. Existing tests were adapted to authenticated
fixtures, with additional account tests. The normal local SQLite database was
backed up using SQLite's backup API before applying revision 0002:

`D:\VisitFlow\backend\.local-backups\visitflow-before-accounts-20261213-162527.db`

At migration, the normal database contained zero leads, zero visits and zero
follow-ups. Before/after counts and hashes matched. Migration tests additionally
verify preservation of a populated old-schema database. No normal demo data or
ownership assignment was added. Legacy unowned records, if present in another
installation, require explicit local assignment to an existing account; they
are never granted to the first person who registers.

## Claude Desktop: remaining personal setup and observed limit

The existing Desktop configuration and other preferences were preserved. The
temporary isolated verification database override was removed; the VisitFlow
entry now loads the normal backend settings. After registration, create an MCP
token in VisitFlow Settings and store it privately as MCP_TOKEN in backend/.env.
Do not paste it into chat. Restart Claude Desktop. Logout revokes this token,
so create a replacement after logging out when MCP access is needed again.

Earlier actual Desktop testing observed lead creation/search/status update and
visit/follow-up creation, with matching REST/UI state in a separate verification
database. One behavior failed: Claude chose 10 AM when only "tomorrow" was given.
Shared/tool guidance now explicitly requires asking for the missing time. A fresh
actual Claude clarification check and post-authentication Desktop workflow run
remain pending your personal account/token. Automated MCP tests passed, but they
do not prove Claude's natural-language decisions. All eight tools were not claimed
as verified through the actual Desktop UI.

## Scope and evidence

This is a local application handoff, not a public production deployment. Email
ownership verification, password recovery, MFA and hosted OAuth were not added.
Public hosting needs its own TLS, operational configuration and security review.

Evidence alongside this report: backend JUnit XML, browser results JSON, final
verification JSON, account/setup guide and desktop/mobile login screenshots.
Private database backups, secrets and browser authentication traces are not
included in the shared outputs.


## Registered account connection update — 13 December 2026

The registered local account is now connected. A private, account-scoped MCP token
was saved directly in the VisitFlow server environment in Claude Desktop's active
configuration; no password or token was printed or shared in chat. Existing
configuration was backed up and other preferences preserved. No backend .env edit
is needed for this Desktop entry. The token expires 12 January 2027; logout or
revocation invalidates it earlier.

The official MCP client launched that exact configuration, discovered all eight
tools and successfully ran an authenticated list_leads database read. Claude
Desktop was then launched and its real chat discovered VisitFlow list_leads.
The live workflow is waiting for the user's Allow once approvals in Desktop.
This confirms connection/discovery; the full eight-tool Desktop workflow and
missing-time clarification are not yet marked passed.

Verification chat: https://claude.ai/chat/e61ca84b-801a-4b55-9b1b-ec20c5c716d8
