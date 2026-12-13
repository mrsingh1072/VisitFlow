"""Local MCP stdio entry point. stdout belongs exclusively to the protocol."""
import logging
import os
from pathlib import Path
import sys

import anyio

BACKEND_ROOT = Path(__file__).resolve().parents[2]
logger = logging.getLogger(__name__)

async def serve():
    # Imported after main sets cwd: relative private SQLite URLs resolve like REST.
    from mcp.server.stdio import stdio_server
    from app.database import session as database
    from app.mcp.registration import create_server
    try:
        server = create_server()
        async with stdio_server() as (read_stream, write_stream):
            await server.run(read_stream, write_stream, server.create_initialization_options())
    finally:
        database.engine.dispose()

def main():
    logging.basicConfig(level=logging.INFO, stream=sys.stderr)
    try:
        os.chdir(BACKEND_ROOT)
        anyio.run(serve)
    except KeyboardInterrupt:
        return 0
    except Exception as exc:
        # Never print configuration values, URLs, SQL or driver exception text.
        logger.error("VisitFlow stdio stopped (%s). Check private configuration and migrations.", type(exc).__name__)
        return 1
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
