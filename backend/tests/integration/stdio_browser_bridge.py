"""Official SDK stdio bridge restricted to the disposable browser-test database."""
import asyncio
import json
import os
from pathlib import Path
import sys
import tempfile
from mcp import Client
from mcp.client.stdio import StdioServerParameters

BACKEND=Path(__file__).resolve().parents[2]

async def main():
    if os.environ.get("VISITFLOW_E2E_ISOLATED")!="1":
        raise RuntimeError("Use the isolated browser runner")
    command=json.load(sys.stdin)
    entry=json.loads((BACKEND.parent/"docs/claude_desktop_config.example.json").read_text(encoding="utf-8"))["mcpServers"]["VisitFlow"]
    parameters=StdioServerParameters(command=entry["command"],args=entry["args"],
        env={**os.environ,**entry["env"]},cwd=tempfile.gettempdir())
    async with Client(parameters,raise_exceptions=True,read_timeout_seconds=15) as client:
        result=await client.call_tool(command["name"],command.get("arguments",{}))
        assert not result.is_error,result
        return result.structured_content["data"]

if __name__=="__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(asyncio.run(main())))
