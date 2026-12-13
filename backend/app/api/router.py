from fastapi import APIRouter
from app.api import dashboard, followups, leads, visits
from app.schemas.common import ErrorResponse

router = APIRouter(prefix="/api", responses={code: {"model": ErrorResponse} for code in [400, 404, 409, 422, 500, 503]})
for child in [leads.router, visits.router, followups.router, dashboard.router]:
    router.include_router(child)
