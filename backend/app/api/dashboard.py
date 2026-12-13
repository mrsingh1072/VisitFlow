from fastapi import APIRouter
from app.api.dependencies import DbSession
from app.schemas.dashboard import DashboardResponse
from app.services.dashboard import get_stats

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])

@router.get("/stats", response_model=DashboardResponse, summary="Read database statistics and recent/upcoming records",
            description="Upcoming means Scheduled or Rescheduled at or after the current Asia/Kolkata time. Lists contain at most five records.")
def dashboard_stats(db: DbSession):
    return get_stats(db)
