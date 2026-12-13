# Claude Desktop production connection — verified 13 December 2026

## Result and cause

Claude Desktop successfully ran all eight VisitFlow tools against Neon PostgreSQL.
The saved Desktop configuration already contained a valid production DATABASE_URL
and an unexpired MCP-kind token belonging to the production account. The failure
was the running Desktop connection retaining older process settings. A full File
→ Exit, confirmation that the window exited, and a fresh launch resolved it.
Merely opening a new chat or editing JSON does not replace the server process.

No password, token, database URL or existing business record was changed to fix
authentication. Authentication and logout/revocation checks remain enforced.
Tool discovery alone is not evidence that authentication works.

Actual verification chat:
https://claude.ai/chat/a94b265d-cb54-4898-a8ef-379fc1893cff

## Verified evidence

- Neon connection succeeded; Alembic revision 0002; configured token exists, has
  kind mcp and passed the real authentication service. Expiry: 12 January 2027.
- Render https://visitflow-58jf.onrender.com/health returned 200 and status ok.
- Vercel https://visit-flow-swart.vercel.app returned 200. The existing Chrome
  session successfully loaded the signed-in dashboard, showing three leads,
  including the exact demo UUID below, its visit at noon IST and its follow-up.
- Claude first read the two existing production leads. It then created only new,
  clearly labeled demo records; no cleanup/reset of production data was run.
- create_lead: fac36e18-6013-4695-b5ea-370f7406bad3, MCP Neon Verification 20261213.
- list_leads: read succeeded, initial total 2.
- update_lead: new demo lead changed Interested → Contacted.
- schedule_visit: 82e4c30c-4b6d-4be5-9069-7ff0c7db4e8b, 20 January 2027, 11 AM IST.
- list_visits: returned the demo visit.
- update_visit: moved that visit to noon, status Rescheduled.
- create_followup: 8870ea28-c030-4bc4-b2cb-f5c0f9d37134, due 20 January 2027,
  10 AM IST, stored as 2027-01-20T04:30:00Z, Pending.
- list_followups: returned the demo follow-up.
- A separate fresh database read asserted all three exact UUIDs, ownership,
  final statuses, parent relationships and persisted times in Neon. The live
  dashboard showed those same records. Existing two leads remained present.

## Repeat the exact configured connection check

The inspector now supports Desktop's actual command/environment. Without this
option, a shell with no private backend .env uses local development settings and
can test a different database than Desktop. This check does not print credentials
or lead contents and makes no business writes:

```powershell
Set-Location 'D:\VisitFlow\backend'
.\.venv\Scripts\python.exe scripts\inspect_mcp.py --transport stdio --check-db --claude-config 'C:\Users\saura\AppData\Local\Claude-Data\anthropicpbc.claude_fnn82j28hfe8t\claude_desktop_config.json'
```

Actual result: authenticated database read passed; eight tools discovered.
This starts a fresh client with the saved config; the separate actual Desktop
workflow above verifies that Desktop itself loaded the working settings.

If logout, token revocation or replacement invalidates the token, sign in to the
production VisitFlow account, open Settings and create a fresh MCP token. Privately
replace only MCP_TOKEN in the active Desktop VisitFlow environment; keep its
production APP_ENV/DATABASE_URL entries. Fully exit/relaunch Desktop and rerun
the read check. Never paste secrets into a chat or commit the configuration.
Do not copy the earlier SQLite/local token into the production connection.

## Checks and deployment scope

- Current MCP/account regression run: 51 passed, 82.64 seconds, disposable SQLite.
- Current TypeScript and production frontend build: passed.
- Historical full backend/browser results remain in FINAL_HANDOFF.md; they were
  not rerun as part of this focused connection repair.
- No production migrations or Render code/config deployment was needed.
- During verification, direct Vercel /settings navigation returned 404 while
  navigation from the root worked. frontend/vercel.json adds the Vite SPA
  fallback so refreshing/deep-linking protected routes reaches React Router.
  This small hosting fix needs a Vercel redeployment to take effect. It has not
  been claimed as verified on the current live deployment.
- Source changes to push: backend/scripts/inspect_mcp.py,
  frontend/vercel.json, docs/CLAUDE_PRODUCTION_VERIFICATION.md.
  No Git commit, push or hosting redeploy was performed in this repair.
- No embedded AI service, AI API credential or new remote MCP service was added.
  Desktop uses the existing local stdio server with the production Neon database.

Registration/logout were not repeated against the production account during this
repair: logout intentionally revokes the MCP token. The existing production login
session was observed working. Account lifecycle/revocation tests passed locally.
