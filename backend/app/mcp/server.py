"""Official MCP SDK v2 server, standalone Streamable HTTP endpoint /mcp."""
from contextlib import asynccontextmanager

from mcp.server.transport_security import TransportSecuritySettings

from mcp.server import Server
from app.mcp.registration import TOOL_SPECS, create_server
from app.core.config import get_settings
from app.database import session as database


def create_app(server: Server | None = None):
    server = create_server() if server is None else server
    settings = get_settings()
    application = server.streamable_http_app(streamable_http_path="/mcp",
        json_response=True, stateless_http=True,
        transport_security=TransportSecuritySettings(
            enable_dns_rebinding_protection=True,
            allowed_hosts=settings.mcp_allowed_hosts,
            allowed_origins=settings.mcp_allowed_origins))
    from app.mcp.auth import MCPAuthentication
    application.add_middleware(MCPAuthentication, session_factory=server.visitflow_session_factory)
    return application

mcp = create_server()
app = create_app(mcp)

# The SDK-provided lifespan owns the Streamable HTTP session manager.
# Dispose the shared process engine after it shuts down; no schema side effects.
_sdk_lifespan = app.router.lifespan_context
@asynccontextmanager
async def lifespan(application):
    try:
        async with _sdk_lifespan(application):
            yield
    finally:
        database.engine.dispose()
app.router.lifespan_context = lifespan
