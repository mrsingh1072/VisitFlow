from uuid import UUID
from fastapi import APIRouter, Response
from app.api.dependencies import DbSession, Page
from app.models.enums import FollowUpStatus
from app.schemas.followup import FollowUpCreate, FollowUpListResponse, FollowUpResponse, FollowUpUpdate
from app.services import followups as service

router = APIRouter(prefix="/followups", tags=["Follow-ups"])

@router.get("", response_model=FollowUpListResponse, summary="List follow-ups by status and lead")
def list_followups(db: DbSession, pagination: Page,
                   status: FollowUpStatus | None = None, lead_id: UUID | None = None):
    return service.list_followups(db, page=pagination.page, page_size=pagination.page_size,
                                  status=status, lead_id=lead_id)

@router.post("", response_model=FollowUpResponse, status_code=201, summary="Create a follow-up with a timezone-aware due date")
def create_followup(payload: FollowUpCreate, db: DbSession):
    return service.create_followup(db, payload)

@router.get("/{followup_id}", response_model=FollowUpResponse, summary="Retrieve a follow-up by UUID")
def get_followup(followup_id: UUID, db: DbSession):
    return service.get_followup(db, followup_id)

@router.patch("/{followup_id}", response_model=FollowUpResponse, summary="Update supplied fields or completion status")
def update_followup(followup_id: UUID, payload: FollowUpUpdate, db: DbSession):
    return service.update_followup(db, followup_id, payload)

@router.delete("/{followup_id}", status_code=204, summary="Delete a follow-up")
def delete_followup(followup_id: UUID, db: DbSession):
    service.delete_followup(db, followup_id)
    return Response(status_code=204)
