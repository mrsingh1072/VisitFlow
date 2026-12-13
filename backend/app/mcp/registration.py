"""One shared registration factory for stdio and Streamable HTTP."""
from functools import partial
from anyio import to_thread
from mcp.server import Server, ServerRequestContext
from mcp.types import CallToolRequestParams, CallToolResult, ListToolsResult, PaginatedRequestParams
from app.database import session as database
from app.mcp.common import execute, result
from app.mcp.tools import followups, leads, visits

TOOL_SPECS = tuple(leads.TOOLS + visits.TOOLS + followups.TOOLS)

def create_server(session_factory=None) -> Server:
    """Inject the session factory for isolated tests; production uses the REST factory."""
    session_factory = database.SessionLocal if session_factory is None else session_factory
    registry = {spec.name: spec for spec in TOOL_SPECS}

    async def list_tools(_context: ServerRequestContext, _params: PaginatedRequestParams | None) -> ListToolsResult:
        return ListToolsResult(tools=[spec.discovery() for spec in registry.values()])

    async def call_tool(_context: ServerRequestContext, params: CallToolRequestParams) -> CallToolResult:
        spec = registry.get(params.name)
        if spec is None:
            return result(code="unknown_tool", message="Unknown VisitFlow tool")
        # SQLAlchemy sync sessions never cross thread/task boundaries.
        return await to_thread.run_sync(partial(execute, spec, params.arguments or {}, session_factory))

    server = Server("VisitFlow", version="0.3.0",
        instructions="Manage persisted real estate enquiries, visits and follow-ups. Only operate on records authorized by the configured account token. Never invent IDs, phone numbers, budgets, property details, dates or times. Use read tools to identify records and ask for clarification if multiple records match or required information is missing. Clearly communicate creates/updates and only confirm them after a successful tool response. Respect tool errors. Dates/times are Indian local time unless an explicit offset is supplied. Do not make unrelated changes. Never call create_followup until the user supplies or explicitly confirms the exact clock time and timezone. Tomorrow specifies a date, not a time; ask instead of choosing a default or deriving a time from a visit.",
        on_list_tools=list_tools, on_call_tool=call_tool)
    server.visitflow_session_factory = session_factory
    return server

