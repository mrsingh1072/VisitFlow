from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.health import router as health_router
from app.api.router import router as api_router
from app.api.auth import router as auth_router
from app.core.config import get_settings
from app.core.errors import register_handlers
from app.database.session import engine

@asynccontextmanager
async def lifespan(_app: FastAPI):
    yield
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

@app.middleware("http")
async def private_responses(request, call_next):
    response = await call_next(request)
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response
