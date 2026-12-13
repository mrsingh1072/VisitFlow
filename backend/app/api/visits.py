from uuid import UUID
from fastapi import APIRouter, Query, Response
from app.api.dependencies import DbSession, Page
from app.models.enums import VisitStatus
from app.schemas.common import CalendarDate
from app.schemas.visit import SiteVisitCreate, SiteVisitListResponse, SiteVisitResponse, SiteVisitUpdate
from app.services import visits as service

router = APIRouter(prefix="/visits", tags=["Site visits"])

@router.get("", response_model=SiteVisitListResponse, summary="Filter visits by date, status, and lead")
def list_visits(db: DbSession, pagination: Page,
                date: CalendarDate | None = Query(None, description="Asia/Kolkata calendar date, YYYY-MM-DD"),
                status: VisitStatus | None = None, lead_id: UUID | None = None):
    return service.list_visits(db, page=pagination.page, page_size=pagination.page_size,
                               visit_date=date, status=status, lead_id=lead_id)

@router.post("", response_model=SiteVisitResponse, status_code=201, summary="Schedule a visit in local Indian time")
def create_visit(payload: SiteVisitCreate, db: DbSession):
    return service.create_visit(db, payload)

@router.get("/{visit_id}", response_model=SiteVisitResponse, summary="Retrieve a visit by UUID")
def get_visit(visit_id: UUID, db: DbSession):
    return service.get_visit(db, visit_id)

@router.patch("/{visit_id}", response_model=SiteVisitResponse, summary="Update or reschedule a visit",
              description="A changed date/time sets Rescheduled unless a status is explicitly supplied.")
def update_visit(visit_id: UUID, payload: SiteVisitUpdate, db: DbSession):
    return service.update_visit(db, visit_id, payload)

@router.delete("/{visit_id}", status_code=204, summary="Delete a site visit")
def delete_visit(visit_id: UUID, db: DbSession):
    service.delete_visit(db, visit_id)
    return Response(status_code=204)
