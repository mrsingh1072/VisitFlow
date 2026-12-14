from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.health import router as health_router
from app.api.router import router as api_router
from app.api.auth import router as auth_router
from app.core.config import get_settings
from app.core.errors import register_handlers
from app.database.session import engine
from app.mcp.server import create_app as create_mcp_app
from starlette.routing import Route

@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Mounted/routed ASGI applications do not run their own lifespan.
    # Enter the SDK lifecycle once so HTTP MCP sessions are available on Render.
    mcp_application = create_mcp_app()
    _app.state.mcp_application = mcp_application
    try:
        async with mcp_application.router.lifespan_context(mcp_application):
            yield
    finally:
        engine.dispose()

settings = get_settings()
app = FastAPI(title="VisitFlow API", version="1.0.0", lifespan=lifespan,
    description="VisitFlow CRM with account-scoped records, password login and revocable sessions.")
register_handlers(app)
app.add_middleware(CORSMiddleware, allow_origins=[settings.frontend_url],
    allow_credentials=True, allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Accept"])
app.include_router(health_router)
app.include_router(api_router)

app.include_router(auth_router)

# Keep the exact public /mcp URL without a trailing-slash redirect. The SDK app
# retains its bearer authentication and host/origin checks; REST stays intact.
class PublicMCPEndpoint:
    async def __call__(self, scope, receive, send):
        await scope["app"].state.mcp_application(scope, receive, send)

app.router.routes.append(Route("/mcp", endpoint=PublicMCPEndpoint(),
    methods=["GET", "POST", "DELETE", "OPTIONS"], include_in_schema=False))

@app.middleware("http")
async def private_responses(request, call_next):
    response = await call_next(request)
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response
