# VisitFlow

**Every lead. Every visit. Every opportunity.**

VisitFlow is a real estate CRM for managing enquiries, property visits and
follow-ups in a private account workspace. It combines a responsive React
application, a FastAPI backend and eight MCP tools that let Claude Desktop work
with the same saved records.

Built for the **Volopay Product & Tech assignment**. Claude uses its own account
and subscription; VisitFlow contains no embedded AI model, inference service or
AI API key.

## Live application

| Resource | Address |
| --- | --- |
| Application | [visit-flow-swart.vercel.app](https://visit-flow-swart.vercel.app) |
| Backend | [visitflow-58jf.onrender.com](https://visitflow-58jf.onrender.com) |
| Public HTTP MCP endpoint | `https://visitflow-58jf.onrender.com/mcp` (account bearer token required) |
| API documentation | [Interactive Swagger documentation](https://visitflow-58jf.onrender.com/docs) |
| Health check | [Backend health](https://visitflow-58jf.onrender.com/health) |
| Repository | [mrsingh1072/VisitFlow](https://github.com/mrsingh1072/VisitFlow) |

**Getting started:** open the application, create an account and sign in. There
is no shared default account or password. Use Settings to generate a private MCP
token when connecting Claude Desktop.

## Features

| Area | Capabilities |
| --- | --- |
| Accounts | Registration, email/password login, persistent sessions and logout |
| Private workspaces | Account ownership enforced for records, searches, dashboard statistics and MCP calls |
| Dashboard | Live lead counts, pipeline distribution, visit overview, recent leads, upcoming visits and pending follow-ups |
| Leads | Create, view, edit, search, filter, sort, paginate and delete enquiries |
| Site visits | Schedule visits, reschedule, update status and filter by lead/date/status |
| Follow-ups | Create reminders, set due times, edit and track completion/cancellation |
| Settings | Account profile, application details, MCP token generation and revocation |
| Claude Desktop | Read and write the same account's records through eight authenticated MCP tools |
| Interface | Responsive layouts, loading and empty states, validation, error feedback and confirmation dialogs |

Lead statuses: `New`, `Contacted`, `Interested`, `Converted`, `Lost`.
Visit statuses: `Scheduled`, `Completed`, `Cancelled`, `Rescheduled`.
Follow-up statuses: `Pending`, `Completed`, `Cancelled`.

## Technology and architecture

| Layer | Technology |
| --- | --- |
| Frontend | React, TypeScript, Vite, Tailwind CSS, React Router, Lucide React, Recharts |
| Backend | Python, FastAPI, Pydantic, SQLAlchemy, Alembic |
| Database | Neon PostgreSQL in production; SQLite for local development |
| Authentication | Argon2id password hashing and opaque, database-backed sessions |
| MCP | Official Python MCP SDK; stdio and Streamable HTTP transports |
| Hosting | Vercel frontend and Render backend |
| Testing | pytest, official MCP client and Playwright with Chrome |

```mermaid
flowchart LR
    Browser[React application on Vercel] -->|HTTPS and session cookie| API[FastAPI on Render]
    API --> Services[Validation and business services]
    Services --> DB[(Neon PostgreSQL)]
    Claude[Claude Desktop] -->|stdio| MCP[Local VisitFlow MCP process]
    MCP -->|Account MCP token| LocalServices[Same business service code]
    LocalServices --> DB
```

The MCP process runs on the computer with Claude Desktop. For production access,
it must use **the same Neon database and an MCP token issued by the production
account**. A local SQLite token cannot authenticate against Neon. The same Render service also hosts the public Streamable HTTP endpoint at
`https://visitflow-58jf.onrender.com/mcp`; no separate web service is required.

```text
VisitFlow/
├── frontend/
│   ├── src/                 Pages, authentication, components, API client and styles
│   ├── tests/               Desktop/mobile browser workflows
│   ├── scripts/run_e2e.py   Isolated browser test runner
│   ├── .env.example
│   ├── vercel.json          SPA route fallback
│   └── package.json
├── backend/
│   ├── app/
│   │   ├── api/             REST routes and authenticated dependencies
│   │   ├── core/            Configuration and sanitized errors
│   │   ├── database/        Engine, sessions and database types
│   │   ├── mcp/             Tool registration and transport entry points
│   │   ├── models/          Account and CRM entities
│   │   ├── schemas/         Request/response validation
│   │   ├── services/        Authentication and business operations
│   │   └── main.py
│   ├── migrations/          Alembic schema revisions
│   ├── scripts/             Inspection, maintenance and test runners
│   ├── tests/
│   ├── .env.example
│   ├── claude_desktop_config.example.json  Secret-free local launch example
│   ├── requirements-lock.txt
│   └── requirements-dev.txt
├── .gitignore
└── README.md
```

This README is self-contained. The application, setup commands and configuration
examples do not require the optional historical `docs` directory.

## Run locally on Windows

Requirements: **Python 3.11+**, **Node.js 22.12+**, npm and Git. Chrome is required
for browser tests. PostgreSQL is optional locally; Docker is not required.

### 1. Get the source and install dependencies

For a fresh checkout only:

```powershell
git clone https://github.com/mrsingh1072/VisitFlow.git D:\VisitFlow
Set-Location D:\VisitFlow\backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt

Set-Location D:\VisitFlow\frontend
npm ci
```

If the project already exists at `D:\VisitFlow`, use that folder. Preserve existing
private configuration and databases; do not clone over them or overwrite `.env`.

### 2. Configure local development

Defaults work without `.env`: SQLite at `backend/visitflow.db`, frontend on port
5173 and API on port 8001. If configuration is needed, create private `.env` files
from the examples **only when they do not already exist**.

`backend/.env` for local development:

```dotenv
APP_ENV=development
DATABASE_URL=
FRONTEND_URL=http://localhost:5173
MCP_TOKEN=
```

`frontend/.env`:

```dotenv
VITE_API_BASE_URL=http://localhost:8001
```

Use the same hostname consistently. `localhost` and `127.0.0.1` are different
browser origins. Environment variables override `backend/.env`, which is loaded
relative to the backend directory, including when Desktop starts the MCP process.

### 3. Apply migrations and start the backend

In terminal 1:

```powershell
Set-Location D:\VisitFlow\backend
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8001
```

Local API documentation: http://localhost:8001/docs.
Health: http://localhost:8001/health. Health checks process liveness; use a real
authenticated request to verify database access.

### 4. Start the frontend

In terminal 2:

```powershell
Set-Location D:\VisitFlow\frontend
npm run dev -- --host localhost --port 5173 --strictPort
```

Open http://localhost:5173 and register your account. Stop local servers with
`Ctrl+C` in their respective terminals.

## Configuration

| Variable | Location | Purpose |
| --- | --- | --- |
| `APP_ENV` | Backend/MCP | `development`, `test` or `production`; production requires PostgreSQL |
| `DATABASE_URL` | Backend/MCP, private | SQLAlchemy connection URL; blank uses SQLite only in development/test |
| `FRONTEND_URL` | Backend | Exact allowed frontend origin, without a path or trailing slash |
| `MCP_TOKEN` | MCP process, private | Account-bound token generated in VisitFlow Settings |
| `MCP_ALLOWED_HOSTS` | HTTP MCP, optional | JSON array of explicit allowed hostnames; loopback defaults |
| `MCP_ALLOWED_ORIGINS` | HTTP MCP, optional | JSON array of exact allowed browser origins |
| `VITE_API_BASE_URL` | Frontend, public | Backend origin without `/api`; captured when Vite builds |
| `SECRET_KEY` | Backend, reserved | Currently unused; sessions use random opaque tokens rather than signed JWTs |

`postgresql://`, `postgres://` and `postgresql+psycopg://` URLs are supported.
Use Neon-provided SSL parameters. Never put a database URL, password or MCP token
in a `VITE_` variable: these variables are included in the public frontend build.

## Production deployment

### Neon PostgreSQL

Create a database and store its connection URL privately. Configure Render and
Claude's production MCP process with the **same database**. `APP_ENV=production`
rejects SQLite and a missing database URL.

Back up existing data before schema changes. Apply reviewed migrations with the
production environment configured:

```powershell
Set-Location D:\VisitFlow\backend
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic current
```

The current account schema is revision `0002`. Do not reset/drop the production
database or use migration downgrade as a repair step.

### Render backend

| Setting | Value |
| --- | --- |
| Root directory | `backend` |
| Build command | `pip install -r requirements-lock.txt` |
| Migration/pre-deploy command | `python -m alembic upgrade head` |
| Start command | `python -m uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
| Health path | `/health` |
| `APP_ENV` | `production` |
| `DATABASE_URL` | Private Neon connection URL |
| `FRONTEND_URL` | `https://visit-flow-swart.vercel.app` |

If the hosting plan has no pre-deploy step, apply migrations through an authorized
deployment job or administrative shell before serving the new schema. Runtime
startup does not create tables automatically. Keep database credentials in
Render environment settings, never in source control.

Production cookies use `Secure`, `HttpOnly` and `SameSite=None` for the separate
Vercel/Render domains. Writes validate trusted origins. Browser privacy settings
that block cross-site cookies can still affect this hosting arrangement.

### Vercel frontend

| Setting | Value |
| --- | --- |
| Root directory | `frontend` |
| Framework | Vite |
| Install command | `npm ci` |
| Build command | `npm run build` |
| Output directory | `dist` |
| `VITE_API_BASE_URL` | `https://visitflow-58jf.onrender.com` |

Redeploy after changing `VITE_API_BASE_URL`; restarting the backend does not
change a built frontend. `frontend/vercel.json` routes direct links such as
`/settings` and `/leads/{id}` to React Router. Deploy that file to prevent hosting
404 errors when refreshing a nested route.

## Connect Claude Desktop

### 1. Generate the correct account token

Sign in to the VisitFlow environment you want Claude to use. Open **Settings →
Claude / MCP Integration → Generate MCP Token**. Copy the token privately; it is
shown once. Generating another replaces the previous MCP token.

- Web sessions expire after 12 hours; MCP tokens expire after 30 days.
- Logging out ends the account's web sessions; Claude's MCP token remains valid until expiry or explicit revocation.
- Explicit token revocation also takes effect on later MCP calls.
- Signing back in alone does not restore a revoked MCP token.

### 2. Merge the Desktop configuration

Use Claude Desktop's **Settings → Desktop app → Extensions → Local MCP servers →
Edit config** to find the active file. The checked Microsoft Store installation
uses:

```text
C:\Users\saura\AppData\Local\Claude-Data\anthropicpbc.claude_fnn82j28hfe8t\claude_desktop_config.json
```

Other installations may use `%APPDATA%\Claude\claude_desktop_config.json`. Verify
the actual location rather than editing a guessed file. Back up the file and
merge the `VisitFlow` entry, preserving other servers and preferences. A
secret-free local launch example is also included in
`backend/claude_desktop_config.example.json`; add the correct private database
and account token settings before use.

**Production configuration template — replace placeholders privately:**

```json
{
  "mcpServers": {
    "VisitFlow": {
      "command": "D:\\VisitFlow\\backend\\.venv\\Scripts\\python.exe",
      "args": ["-u", "-m", "app.mcp.stdio"],
      "env": {
        "PYTHONPATH": "D:\\VisitFlow\\backend",
        "APP_ENV": "production",
        "DATABASE_URL": "<same private Neon URL used by Render>",
        "MCP_TOKEN": "<token generated by your production VisitFlow account>"
      }
    }
  }
}
```

For local development, use `APP_ENV=development`, the local backend's SQLite URL
and a token issued by the local account. Do not mix local and production tokens.
The default SQLite URL is `sqlite:///D:/VisitFlow/backend/visitflow.db` for this
project location. Keep the Desktop config private; it contains credentials.

### 3. Fully restart and verify

Choose **File → Exit** in Claude Desktop, then reopen it. Closing a chat or editing
JSON does not guarantee the running MCP process reloads its environment.

Check the exact saved Desktop configuration with the official MCP client:

```powershell
Set-Location D:\VisitFlow\backend
.\.venv\Scripts\python.exe scripts\inspect_mcp.py --transport stdio --check-db --claude-config 'C:\Users\saura\AppData\Local\Claude-Data\anthropicpbc.claude_fnn82j28hfe8t\claude_desktop_config.json'
```

Expected: **database read check passed** and **eight tools discovered**. This
command reads at most one lead without printing record contents or credentials.
Without `--claude-config`, the inspector uses the shell/backend environment,
which may point to a different database than Desktop.

Start a Claude chat with a read-only request:

> Use VisitFlow's list_leads tool to retrieve my existing leads. Do not create,
> update or delete anything.

Approve the requested tool use in Desktop. After the read succeeds, example
workflows include creating an enquiry, updating its status, scheduling a visit
and adding a follow-up with a confirmed due time. Claude should use returned
UUIDs and ask for missing details before writing.


### Public HTTP connector for Claude and reviewers

Server URL: `https://visitflow-58jf.onrender.com/mcp`. It uses Streamable HTTP on
HTTPS port 443. Authentication is required; a browser opening the link without
a credential receives 401, rather than exposing account data.

In Claude Customize → Connectors → Add custom connector, enter the URL. Select
API key authentication, then Authorization: Bearer. Privately enter an MCP token
from the production VisitFlow account's Settings. Do not put the token in the
URL, GitHub or a submission form. Each reviewer can register their own VisitFlow
account and generate their own token; accounts do not share CRM records.

The existing Render process serves REST and MCP using the same production Neon
database. The application starts the SDK lifespan alongside FastAPI and admits
the exact Render-provided external hostname while keeping DNS-rebinding checks
enabled. Existing stdio support remains available as an alternative.

### Available tools

| Tool | Purpose |
| --- | --- |
| `create_lead` | Save an enquiry with name, phone, property type and preferred location |
| `list_leads` | Search/filter saved leads and retrieve their actual IDs |
| `update_lead` | Update supplied fields of a lead identified by UUID |
| `schedule_visit` | Schedule a property visit for an existing lead |
| `list_visits` | Read visits by lead, date or status |
| `update_visit` | Change visit details, time or status |
| `create_followup` | Save a follow-up with an explicit date, time and timezone |
| `list_followups` | Read follow-ups by lead or status |

MCP lists use bounded `limit`/`offset` pagination. Results contain
`success`, `data` and `error`; failed calls set the protocol error flag. Tools
reuse REST validation, ownership rules and database transactions.

### Optional Streamable HTTP transport

Desktop stdio does not require this server. For a separate compatible client:

```powershell
Set-Location D:\VisitFlow\backend
.\.venv\Scripts\python.exe -m uvicorn app.mcp.server:app --host 127.0.0.1 --port 8002
.\.venv\Scripts\python.exe scripts\inspect_mcp.py --url http://127.0.0.1:8002/mcp --check-db
```

Endpoint: `http://127.0.0.1:8002/mcp`. HTTP requires
`Authorization: Bearer <account MCP token>`. The inspector reads `MCP_TOKEN`
privately from backend settings. Browser cookies cannot authorize MCP. Keep
explicit host/origin allowlists; do not expose this local listener publicly.

## REST API and data rules

| Endpoint | Methods |
| --- | --- |
| `/api/auth/register` | POST |
| `/api/auth/login` | POST |
| `/api/auth/me` | GET |
| `/api/auth/logout` | POST |
| `/api/auth/mcp-token` | POST, DELETE |
| `/api/leads` | GET, POST |
| `/api/leads/{lead_id}` | GET, PATCH, DELETE |
| `/api/visits` | GET, POST |
| `/api/visits/{visit_id}` | GET, PATCH, DELETE |
| `/api/followups` | GET, POST |
| `/api/followups/{followup_id}` | GET, PATCH, DELETE |
| `/api/dashboard/stats` | GET |
| `/health` | GET, public liveness check |

See the running Swagger documentation for exact request schemas and filters.
REST list responses include `items`, `total`, `page` and `page_size`. CRM
endpoints require the account session cookie; another account's record returns
404. Unknown input fields are rejected and clients cannot choose record owners.

- Records use UUIDs and UTC creation/update timestamps.
- Leads own visits/follow-ups; deleting a lead with children returns 409.
- Budgets are positive exact decimal amounts, serialized as strings.
- Visits use Indian local date/time, e.g. `2027-01-20` and `11:00`.
- Follow-up due dates require an ISO 8601 offset, e.g.
  `2027-01-20T10:00:00+05:30`; storage/responses use UTC (`04:30Z`).
- Changing a visit's date/time marks it Rescheduled unless status is supplied.
- Follow-ups are stored reminders; the app does not send email/SMS notifications.

The database contains `users`, `auth_sessions`, `auth_throttles`, `leads`,
`site_visits` and `followups`, plus Alembic migration metadata. Only password
hashes and session/token hashes are stored. Login attempts are throttled and
errors do not return SQL, driver messages or credentials.

### Existing records and migrations

Migration `0002` preserves old CRM IDs and fields while adding account ownership.
Unowned legacy records are never automatically granted to the first registrant.
If migrating an existing installation, register the intended account and preview
assignment against the intended database:

```powershell
Set-Location D:\VisitFlow\backend
.\.venv\Scripts\python.exe scripts\assign_legacy.py --email 'your-account@example.com'
```

After checking the account and count, add `--apply` to explicitly assign only
unowned leads. Existing account-owned leads are untouched; child records inherit
their lead's ownership. Back up the database first.

## Tests and quality checks

Backend tests with disposable SQLite databases:

```powershell
Set-Location D:\VisitFlow\backend
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe scripts\run_integration.py
```

To include a new isolated PostgreSQL cluster using installed Windows binaries:

```powershell
.\.venv\Scripts\python.exe scripts\run_integration.py --postgres-bin 'D:\PostgreSQL\17\bin'
```

The runner creates a new temporary cluster and stops/removes only that cluster.
It does not reset existing databases. Without `--postgres-bin`, it explicitly
reports SQLite-only testing. Development test dependencies are listed in
`backend/requirements-dev.txt`; the locked environment includes the test tools.

Frontend and real-browser checks:

```powershell
Set-Location D:\VisitFlow\frontend
npm run typecheck
npm run build
npm run test:e2e
```

The browser runner uses installed Chrome, temporary accounts/databases and its
own REST/MCP processes. Artifacts are saved under ignored `test-results`
directories. Do not run write tests against production accounts/data.

### Recorded verification

Results below were observed on **13 December 2026**, rather than a guarantee
about future deployments or changed credentials:

| Check | Observed result |
| --- | --- |
| Full account release backend suite, SQLite + isolated PostgreSQL | 186 passed |
| Account release desktop/mobile browser workflows | 20 passed |
| Latest focused MCP/account regression suite | 51 passed |
| Latest TypeScript and production build | Passed |
| Production Neon authentication/migration revision | Passed; revision 0002 |
| Render `/health` and Vercel root | HTTP 200 |
| Actual Claude Desktop, production Neon | All eight tools passed |
| MCP changes visible in deployed frontend | Verified on the signed-in dashboard |

The production run read existing leads first, then created clearly labeled demo
records, updated the demo lead, scheduled/rescheduled its visit and saved/listed
its follow-up. UUIDs, ownership, final status and times were independently checked
in Neon. Existing records were not modified or deleted. Demo records were kept
as verification evidence. Direct Vercel nested-route refreshes require deploying
the included SPA fallback configuration.

## Troubleshooting

| Symptom | Check or fix |
| --- | --- |
| Claude discovers tools but returns `authentication_required` | Confirm the token belongs to the same database/account, is MCP-kind, is unexpired and has not been revoked; fully exit/reopen Desktop |
| Claude stops after logout on an older backend deployment | Deploy the browser/MCP logout separation fix, then replace the already revoked token and restart Desktop |
| Shell check differs from Desktop | Run the inspector with `--claude-config`; shell defaults may use local SQLite |
| Empty lists despite saved production records | Check the database target and signed-in account; account-owned records are private |
| Desktop does not find the server | Check the active config location, absolute Python path, installed dependencies and valid JSON |
| Frontend calls localhost after deployment | Set production `VITE_API_BASE_URL` and rebuild/redeploy Vercel |
| Vercel `/settings` or a lead link returns 404 on refresh | Deploy `frontend/vercel.json` with Vercel root directory `frontend` |
| Browser API calls fail | Check Render health, exact `FRONTEND_URL`, frontend API origin and cookie/privacy settings |
| Database/schema unavailable | Check private connection settings and run reviewed migrations against the intended database |
| Follow-up appears at a different time | Supply an explicit offset; the UI displays IST while API due dates use UTC |

Keep `.env`, Desktop config, tokens, database credentials and backups out of Git.
Environment examples must contain placeholders or blank secret values only. If a
real credential was ever committed, revoke/rotate it: removing the current value
does not remove it from Git history.

## Scope

VisitFlow provides account-based CRM and external MCP access. Email ownership
verification, password recovery, MFA, outbound notifications, payments and hosted
Claude OAuth are not implemented. There is no in-app AI chat or AI API integration.
Production operation still requires appropriate hosting configuration, backups
and credential management. No license is declared in this repository.


### Connection repair note — 14 December 2026

The recurring Claude authentication failure was traced to the website logout
removing MCP sessions from Neon. Browser logout now revokes web sessions only.
MCP tokens remain account-scoped, expire after 30 days and can be revoked or
replaced explicitly in Settings. Expired/revoked tokens still fail validation.
This change requires deploying the updated backend on Render; changing only the
local source does not change the live logout behavior. A previously revoked
token must be replaced privately in Desktop and Claude must fully restart.
