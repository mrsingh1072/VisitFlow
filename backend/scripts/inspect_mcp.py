"""Read-only discovery using the official MCP client; no business writes."""
import argparse
import asyncio
import json
import os
from pathlib import Path
import sys
from mcp import Client
from mcp.client.stdio import StdioServerParameters
from mcp.client.streamable_http import streamable_http_client
import httpx2

BACKEND = Path(__file__).resolve().parents[1]

def desktop_parameters(path: Path) -> StdioServerParameters:
    """Use Desktop's actual process settings instead of the shell's defaults."""
    config = json.loads(path.read_text(encoding="utf-8-sig"))
    entry = config["mcpServers"]["VisitFlow"]
    env = {**os.environ, **entry.get("env", {})}
    return StdioServerParameters(command=entry["command"], args=entry.get("args", []),
        cwd=BACKEND, env=env)


async def discover(url: str, as_json: bool, transport: str = "http", check_db: bool = False,
                   claude_config: Path | None = None):
    sys.path.insert(0, str(BACKEND))
    from app.core.config import get_settings
    target = None if transport == "http" else StdioServerParameters(
        command=sys.executable, args=["-u", "-m", "app.mcp.stdio"], cwd=BACKEND,
        env={**os.environ, "PYTHONPATH": str(BACKEND)})
    if claude_config is not None:
        if transport != "stdio":
            raise ValueError("Desktop configuration requires stdio transport")
        target = desktop_parameters(claude_config)
    from contextlib import AsyncExitStack
    async with AsyncExitStack() as stack:
        if transport == "http":
            http = await stack.enter_async_context(httpx2.AsyncClient(headers={"Authorization": "Bearer " + get_settings().mcp_token.get_secret_value()}))
            target = streamable_http_client(url, http_client=http)
        connection = await stack.enter_async_context(Client(target, read_timeout_seconds=15))
        listing = await connection.list_tools()
        if check_db:
            probe = await connection.call_tool("list_leads", {"limit": 1})
            if probe.is_error:
                code = (probe.structured_content or {}).get("error", {}).get("code", "tool_error")
                # Print only known categories; never echo server/driver messages.
                safe = code if code in {"authentication_required", "database_unavailable", "database_error"} else "tool_error"
                print(f"Database read check failed ({safe}).", file=sys.stderr)
                raise RuntimeError("Database read check failed")
            print("Database read check passed (list_leads); record contents omitted.", file=sys.stderr)
        if as_json:
            print(json.dumps([tool.model_dump(mode="json", by_alias=True, exclude_none=True)
                              for tool in listing.tools], indent=2))
        else:
            print(f"Discovered {len(listing.tools)} tools")
            for tool in listing.tools:
                print(f"- {tool.name}: {tool.description}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8002/mcp")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--transport", choices=["http", "stdio"], default="http")
    parser.add_argument("--check-db", action="store_true", help="Read at most one lead to check connectivity; do not print record contents")
    parser.add_argument("--claude-config", type=Path,
        help="Read the actual Desktop VisitFlow command/environment privately; requires --transport stdio")
    args = parser.parse_args()
    try:
        asyncio.run(discover(args.url, args.json, args.transport, args.check_db, args.claude_config))
    except Exception:
        print("MCP discovery failed. Check private configuration, migrations, launcher path or the HTTP endpoint/allowlists.", file=sys.stderr)
        raise SystemExit(1) from None
