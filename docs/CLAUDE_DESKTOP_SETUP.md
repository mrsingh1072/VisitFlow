# VisitFlow — Claude Desktop setup

> Current account-aware behavior supersedes earlier unauthenticated phase notes. See [Accounts and security](ACCOUNTS_AND_SECURITY.md) for login/logout, ownership, private MCP tokens and the actual Desktop findings.

Phase 6, Windows, D:\VisitFlow. **The stdio server and sample command are tested with the official MCP SDK client. Actual Claude Desktop connection and natural-language workflows remain pending because Claude Desktop was not detected on this computer.** No global Claude configuration was created or modified.

## Local architecture and prerequisites

Claude Desktop launches D:\VisitFlow\backend\.venv\Scripts\python.exe -u -m app.mcp.stdio as a child process and communicates over stdin/stdout. No local TCP port or running HTTP server is needed for that connection. The venv was verified to exist, with official MCP SDK 2.3.0. The launcher uses the installed SDK's stdio_server, Server.run and create_initialization_options APIs.

Both transports obtain fresh Server instances from app.mcp.registration.create_server. The eight tools, Pydantic schemas, services, SQLAlchemy sessions and database configuration are shared. app.mcp.server remains the existing Streamable HTTP entry point.

First migrate the configured local database:

~~~powershell
Set-Location 'D:\VisitFlow\backend'
Test-Path '.\.venv\Scripts\python.exe'
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m alembic upgrade head
~~~

Preserve existing configuration. For a fresh checkout only, create .venv/install requirements-lock.txt as described in README. Do not put passwords into the JSON below. Backend settings load D:\VisitFlow\backend\.env, with process environment taking precedence. An absent/blank DATABASE_URL in development uses the existing backend/visitflow.db. For PostgreSQL, put the private URL in the existing backend configuration and use that SAME configuration for migrations, REST and Desktop.

Desktop does not reliably inherit variables from your terminal. If REST currently depends on a terminal-only DATABASE_URL override, move the intended shared private configuration into backend/.env yourself or arrange the Desktop process environment privately. Do not assume different per-terminal overrides identify the same database. Never copy a database credential into VITE_ variables, tool arguments, chat prompts or the example JSON.

## Configure Desktop manually

Install/open Claude Desktop if needed. In its settings, locate the developer/local MCP configuration editor. The standard Windows file is %APPDATA%\Claude\claude_desktop_config.json. Open the settings editor to confirm the location for your installed release. The SDK's host guide documents this configuration file and the need for a full restart after edits. [Official SDK host setup](https://github.com/modelcontextprotocol/python-sdk/blob/main/docs/get-started/real-host.md)

Back up an existing configuration before editing. These are commands for YOU to run; this phase did not run them against global settings:

~~~powershell
$visitFlowClaudeConfig = Join-Path $env:APPDATA 'Claude\claude_desktop_config.json'
if (Test-Path -LiteralPath $visitFlowClaudeConfig) {
    $visitFlowClaudeBackup = "$visitFlowClaudeConfig.backup-$(Get-Date -Format yyyyMMdd-HHmmss)"
    Copy-Item -LiteralPath $visitFlowClaudeConfig -Destination $visitFlowClaudeBackup
}
~~~

Open the existing JSON and **merge only the VisitFlow member into its existing mcpServers object**. Keep every other server and every unrelated top-level setting. If VisitFlow already exists, review it rather than blindly replacing it. If the file is new, use the complete example. The committed docs/claude_desktop_config.example.json contains:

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

There are no secrets, database overrides or undocumented cwd settings in this example. PYTHONPATH makes the module importable from Desktop's arbitrary launch directory; the launcher changes its own working directory to backend BEFORE importing database settings, so relative SQLite URLs behave like the documented REST launch. It also loads the backend-relative private .env. The exact example command was exercised from unrelated temporary working directories.

Save valid UTF-8 JSON with normal double quotes and no trailing commas. You can validate without printing the contents:

~~~powershell
$null = Get-Content -LiteralPath $visitFlowClaudeConfig -Raw | ConvertFrom-Json
~~~

Fully quit Claude Desktop, including its tray/background instance, then reopen it. Start a new chat and inspect its available tools/local servers for VisitFlow. Labels can vary with Desktop release and organization policy. Check for these exact eight tools:

1. create_lead
2. list_leads
3. update_lead
4. schedule_visit
5. list_visits
6. update_visit
7. create_followup
8. list_followups

Use Desktop's normal action approval controls. A listed tool is not proof that a write or natural-language workflow succeeded.

## Read-only protocol and database checks

This works even before Desktop is installed:

~~~powershell
Set-Location 'D:\VisitFlow\backend'
.\.venv\Scripts\python.exe scripts\inspect_mcp.py --transport stdio --check-db
.\.venv\Scripts\python.exe scripts\inspect_mcp.py --transport stdio --json
~~~

The first command initializes the official SDK client, discovers tools, and calls list_leads with limit=1 to test an actual database read. It prints only a success diagnostic, not contact records. Discovery alone does not establish database connectivity. The second command prints the real schemas, including required/optional arguments.

For a direct startup diagnostic:

~~~powershell
$env:PYTHONPATH = 'D:\VisitFlow\backend'
& 'D:\VisitFlow\backend\.venv\Scripts\python.exe' -u -m app.mcp.stdio
~~~

It normally waits silently for protocol input. That is expected; Ctrl+C stops it. Do not type ordinary text into its input. stdout is reserved for MCP JSON-RPC; diagnostics go to stderr. Normal stdin closure shuts it down and disposes the engine. Configuration/startup failures produce a nonzero exit and a sanitized diagnostic.

## Manual Claude workflow checklist — all pending

These prompts are a **manual test plan**, not claimed Claude executions. Use non-sensitive verification records in a separate disposable database shared by Claude/REST/frontend. The automated suite creates and cleans its own databases; do not point it at ordinary data. For manual verification, configure a separate test database privately and migrate it; ensure every process points to it before creating records. Keep a record of the exact tool arguments, returned UUID and REST/UI evidence. Do not delete unrelated records.

The current user date is 11 December 2026 in Asia/Kolkata. The example visit date below is 12 December 2026. If running later, choose an appropriate future date and state it explicitly.

| Test | Ask Claude | Check |
| --- | --- | --- |
| A | Create a lead named Rahul Sharma. His phone number is 9876543210. He wants a 2BHK apartment in Vijayawada with a budget of 5000000. Set the status to Interested. | create_lead receives bedrooms=2 and budget 5000000; success returns an actual UUID. Match every saved field in GET /api/leads/{id} and the Leads UI. Stop/restart REST against the same DB and reload. |
| B | Show me all Interested leads in Vijayawada. | list_leads uses status=Interested and preferred_location=Vijayawada; paginate while has_more is true. Only matching real records are reported. |
| C | Update Rahul Sharma's lead status to Contacted. | Read first to identify the UUID. If multiple matches exist, ask which record. update_lead changes only the chosen record and returns success; REST/UI agree. |
| D | Schedule a property visit for Rahul Sharma for a 2BHK apartment in Vijayawada on 12 December 2026 at 11 AM. | Resolve the lead and obtain a specific property name if the description is insufficient. schedule_visit sends explicit property_name/property_location, 2026-12-12 and 11:00 IST. Match returned UUID in REST and dashboard upcoming visits. |
| E | Create a follow-up for Rahul Sharma to call him about the property options tomorrow. | Ask for the missing due time, and clarify the lead if needed. After an answer such as 10 AM IST, resolve tomorrow relative to current Indian date and send an aware timestamp. Verify UTC response and IST display in Follow-ups. |
| F | Show me all upcoming scheduled property visits. | list_visits returns actual records. Fetch Scheduled and, when intended, Rescheduled, paginate, and compare date/time to the current Indian date/time. Report the as-of time and only actual future matches. |

list_visits supports exact visit_date/status/lead_id plus limit/offset; it does NOT provide an upcoming-range switch. Do not add an unsupported argument or claim every Scheduled record is future. Existing backend dashboard statistics perform the authoritative current-IST upcoming calculation.

Also request update_visit on the returned visit UUID and list_followups for the chosen lead, to manually exercise the two tools not directly named by the six prompts. Verify errors with deliberately invalid test input and confirm there is no claimed success or new row.

The shared server instructions tell hosts to read before choosing IDs, ask about ambiguous records or missing facts, clearly communicate creates/updates, and confirm success only after a successful tool result. These instructions are guidance, not an enforcement mechanism for an external model. Actual Claude compliance is unverified. Never invent IDs, phone numbers, budgets, due times or unrelated changes. No destructive tools were added.

## REST, HTTP MCP and frontend startup

Terminal 1:

~~~powershell
Set-Location 'D:\VisitFlow\backend'
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8001
~~~

Terminal 2, optional existing HTTP transport:

~~~powershell
Set-Location 'D:\VisitFlow\backend'
.\.venv\Scripts\python.exe -m uvicorn app.mcp.server:app --host 127.0.0.1 --port 8002
~~~

Terminal 3:

~~~powershell
Set-Location 'D:\VisitFlow\frontend'
npm run dev -- --host localhost --port 5173 --strictPort
~~~

Frontend: http://localhost:5173; REST docs: http://localhost:8001/docs.
HTTP MCP: http://127.0.0.1:8002/mcp, stateless Streamable HTTP/JSON responses.
Claude Desktop starts its own stdio child independently; do not paste this HTTP
URL into the local stdio JSON. HTTP discovery remains:

~~~powershell
Set-Location 'D:\VisitFlow\backend'
.\.venv\Scripts\python.exe scripts\inspect_mcp.py --url http://127.0.0.1:8002/mcp --check-db
~~~

## Troubleshooting

| Symptom | Check |
| --- | --- |
| No VisitFlow server | Valid JSON merge, exact executable/module paths, full Desktop restart, relevant organization policy. Desktop app was not found here, so actual UI labels are not verified locally. |
| ModuleNotFoundError | PYTHONPATH points to D:\VisitFlow\backend and the venv exists. No npm/uv wrapper or new dependency download is necessary. |
| Immediate exit | Run the exact launcher and read stderr. Check private settings and installed requirements without posting credentials/log dumps publicly. |
| Launch waits silently | Expected until a protocol client connects. Use the read-only discovery command. |
| Database unavailable/schema missing | Run migrations against the same private DATABASE_URL; check database service and folder permissions. /health alone is not readiness. |
| Records missing from frontend | REST and Desktop may use different DATABASE_URL overrides. Compare the saved UUID in both interfaces; restart and reload. |
| Tool failure | Respect isError/error.code. Missing parent/record returns not_found; invalid values return validation_error. Do not retry writes blindly or announce success. |
| Visit missing from upcoming | Check IST date/time and status. Past, Completed or Cancelled visits are not upcoming; look in Site Visits. |
| Wrong follow-up time | Include an explicit offset in tool input. UI interprets its datetime-local value as IST. A vague "tomorrow" needs a specific time. |
| Client reports protocol corruption | Remove prints/banners from stdout. Only the SDK writes protocol output; diagnostics belong on stderr. |

Desktop log locations can vary by release: the SDK guide lists %APPDATA%\Claude\logs, while current Claude Help lists %LOCALAPPDATA%\Claude\logs. Check the app's diagnostics and both locations for mcp.log and mcp-server-VisitFlow.log. Logs may contain record data; keep them private. [Claude troubleshooting](https://support.claude.com/en/articles/10949351-getting-started-with-local-mcp-servers-on-claude-desktop)

## Future remote connector — not deployed

The existing endpoint path is /mcp with Streamable HTTP. There is no production URL.
A future remote connector needs a reachable HTTPS deployment and authentication/
authorization compatible with the supported Claude connector flow. Requests come
from Anthropic infrastructure, so localhost is not a remote endpoint. [Official
remote connector guide](https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp)

Before public access, implement and verify MCP access protection, authenticated
user identity, workspace isolation and per-record authorization for REST and MCP.
Use supported authorization discovery/token validation and least privilege; do not
hardcode a shared production password. Configure production APP_ENV, private
PostgreSQL DATABASE_URL, FRONTEND_URL, MCP_ALLOWED_HOSTS and MCP_ALLOWED_ORIGINS.
SECRET_KEY is currently an unused reserved placeholder and does not enable auth.
Store credentials privately on the backend; never send them as tool arguments.

After separately approved deployment: verify TLS/proxy handling, authorized
initialization/discovery, token/permission failures, workspace boundaries,
production database migrations, real connector reachability and the manual
workflows with safe test records. Set exact public Host/Origin values, operational
logging/limits and recovery controls. CORS and Host/Origin checks are not access
control. No tunnel, public endpoint, new authentication system or deployment was
created during Phase 6. Phase 7 has not started.

