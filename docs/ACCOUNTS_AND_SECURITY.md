# VisitFlow accounts and final local setup

Updated 13 December 2026. The earlier unauthenticated phase notes are historical.
This guide describes the current account-aware application.

## What is implemented

- Create an account with name, email and a password of 12–128 characters.
- Sign in with email/password, reload and continue the same session.
- Log out; server-side sessions and MCP access tokens for that account are revoked.
- Protected application routes return to the requested internal page after sign-in.
- Each account owns its leads; visits and follow-ups inherit their parent lead's
  ownership. Lists, searches, statistics, detail reads, updates, deletes and parent
  selection enforce that boundary.
- Authenticated profile/name/email and a visible Log out button.
- Private, revocable MCP tokens created in Settings; all eight tools remain.
- Existing IST/UTC behavior and CRM forms remain intact.

Passwords use Argon2id through pwdlib's recommended implementation. Browser session
tokens are random opaque values; only SHA-256 token hashes are stored. Cookies
are HttpOnly, SameSite=Lax and Secure in production. Sessions expire after 12 hours,
and API responses are no-store. See the relevant [FastAPI hashing guidance](https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/) and [OWASP session guidance](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html).

Login attempts are limited per email/client address to ten per 15-minute window.
Registration is bounded per client address. Untrusted browser origins are rejected
for writes, including login/logout. A generic message handles incorrect login
credentials. Database sessions, hashed tokens and user UUIDs provide durable
revocation rather than a cosmetic frontend logout.

## Install and start on Windows

Docker is optional and is not required for local development. Keep the existing
D:\VisitFlow project and virtual environment. On a fresh installation only:

~~~powershell
Set-Location 'D:\VisitFlow\backend'
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
Set-Location 'D:\VisitFlow\frontend'
npm ci
~~~

Preserve existing .env files. Backend defaults use backend/visitflow.db; production
requires a private PostgreSQL URL. No default user or shared password is created.

Terminal 1:

~~~powershell
Set-Location 'D:\VisitFlow\backend'
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8001
~~~

Terminal 2:

~~~powershell
Set-Location 'D:\VisitFlow\frontend'
npm run dev -- --host localhost --port 5173 --strictPort
~~~

Open **http://localhost:5173/register** to create YOUR account, then sign in as
needed. Use the same hostname for frontend/API cookies. Defaults align
VITE_API_BASE_URL=http://localhost:8001 and FRONTEND_URL=http://localhost:5173.
If changing origins, update both settings consistently and restart the processes.
Do not copy .env.example over existing private configuration.

REST documentation: http://localhost:8001/docs. /health is public liveness only;
CRM operations require a valid account session.

## Migration and existing records

Revision 0002 adds users, session/token hashes, login-attempt counters and nullable
lead ownership. It preserves existing lead/visit/follow-up IDs and fields.
Existing unowned records remain in the database and are NOT exposed to whoever
happens to register first.

After registering the intended account, preview legacy assignment locally:

~~~powershell
Set-Location 'D:\VisitFlow\backend'
.\.venv\Scripts\python.exe scripts\assign_legacy.py --email 'your-account@example.com'
~~~

Review the target account and count. Only if that account should own all remaining
unclaimed records, explicitly apply:

~~~powershell
.\.venv\Scripts\python.exe scripts\assign_legacy.py --email 'your-account@example.com' --apply
~~~

This local maintenance command changes only leads whose owner_id is null; child
records follow the lead's ownership. It does not reassign another account's data.
Back up a real database before migration/assignment. Do not run downgrade against
business data; automated downgrade tests use disposable databases only.

## Account API

| Endpoint | Behavior |
| --- | --- |
| POST /api/auth/register | Create account and establish HttpOnly cookie session |
| POST /api/auth/login | Validate credentials and establish a fresh session |
| GET /api/auth/me | Return only current account ID/name/email |
| POST /api/auth/logout | Revoke account sessions and MCP tokens; clear cookie |
| POST /api/auth/mcp-token | Replace prior MCP token; return a new private token once |
| DELETE /api/auth/mcp-token | Revoke account MCP tokens |

CRM endpoints retain their existing schemas and paths, with authentication
required. A record owned by another account returns 404. owner_id is not an
accepted create/update input, so a client cannot select another owner.

No password or session token is stored in localStorage. The browser sends the
session cookie with API requests. Query caches are cleared on account change and
logout; a stale 401 from a previous account cannot log a new account out.

## Claude Desktop and MCP

Go to Settings in the signed-in VisitFlow application and choose **Create MCP
token**. Copy the token privately. Creating another revokes the previous token;
logging out revokes all account sessions and MCP tokens. The token expires after
30 days. Never paste it into a Claude conversation, commit it or put it into a
VITE_ variable.

Set MCP_TOKEN in D:\VisitFlow\backend\.env privately, or in the local stdio process
environment. This account token is NOT a database password. The committed JSON
example contains only paths and loads private backend settings.

Existing local command:

~~~powershell
Set-Location 'D:\VisitFlow\backend'
$env:PYTHONPATH = 'D:\VisitFlow\backend'
.\.venv\Scripts\python.exe -u -m app.mcp.stdio
~~~

Desktop starts this child itself. Back up and merge its existing configuration;
keep other servers/preferences. Restart Desktop fully after changes. Use Desktop
app → Extensions → Local MCP servers → Edit config to find the ACTUAL file.
On the checked Microsoft Store build, the active file is under
%LOCALAPPDATA%\Claude-Data\anthropicpbc.claude_fnn82j28hfe8t, rather than the older
%APPDATA%\Claude location. Do not assume either path without checking.

The earlier live-verification entry was pointed at an isolated database. When
connecting your real account, use the standard example's PYTHONPATH entry and
remove temporary APP_ENV/DATABASE_URL overrides so stdio and REST load the SAME
private backend settings. Keep the verification database separate from business
data. A blank, expired, revoked or wrong-kind MCP token cannot read/write records.

Read-only official SDK check:

~~~powershell
Set-Location 'D:\VisitFlow\backend'
.\.venv\Scripts\python.exe scripts\inspect_mcp.py --transport stdio --check-db
~~~

Optional local HTTP transport:

~~~powershell
.\.venv\Scripts\python.exe -m uvicorn app.mcp.server:app --host 127.0.0.1 --port 8002
.\.venv\Scripts\python.exe scripts\inspect_mcp.py --url http://127.0.0.1:8002/mcp --check-db
~~~

HTTP requires Authorization: Bearer with a valid account MCP token. Browser
session cookies/tokens do not authorize MCP. Host/Origin protection remains on.
The inspector reads MCP_TOKEN from private backend settings and does not print it.
Logout/revocation takes effect on subsequent HTTP requests and stdio tool calls.

Eight unchanged tool names: create_lead, list_leads, update_lead, schedule_visit,
list_visits, update_visit, create_followup, list_followups.

## Actual Claude results versus automated verification

Actual Desktop testing created Rahul Sharma, searched him, changed Interested to
Contacted, and created a visit/follow-up in the isolated database. Lead UUID
198959de-b815-4011-a4c6-845174784373 matched REST and the reloaded Leads page.

One actual behavioral check FAILED: Claude chose 10 AM for a follow-up when the
request said only tomorrow. The tool and shared instructions have been made more
explicit about asking for a clock time/timezone before calling create_followup.
These are host instructions, not a proof that a model will always comply.
A fresh manual check of that behavior with the new account-token connection
remains necessary. Do not describe that clarification check as passed.

Automated tests separately verify both MCP transports, account ownership,
revoked/expired tokens, session lifecycle, existing business rules and actual
database persistence. They do not simulate Claude's natural-language decisions.

## Verification

~~~powershell
Set-Location 'D:\VisitFlow\backend'
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe scripts\run_integration.py --postgres-bin 'D:\PostgreSQL\17\bin'
Set-Location 'D:\VisitFlow\frontend'
npm run typecheck
npm run build
npm run test:e2e
~~~

The backend runner creates its own disposable PostgreSQL cluster and SQLite
databases. The browser runner registers temporary accounts and uses actual REST,
HTTP MCP and stdio operations. It does not seed or alter normal business data.

## Limits

This is ready for local account-based use once checks in FINAL_HANDOFF.md pass.
No public deployment, production URL or external AI API was added. Email ownership
verification, password recovery, MFA and a hosted Claude OAuth connector are not
implemented. Before public multi-user deployment, separately review operational
rate limits, TLS/proxy/cookie configuration, credentials/backup recovery and
independent security testing. CORS alone is never authorization.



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
