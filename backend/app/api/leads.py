from typing import Literal
from uuid import UUID
from fastapi import APIRouter, Query, Response
from app.api.dependencies import DbSession, Page
from app.models.enums import LeadStatus
from app.schemas.lead import LeadCreate, LeadListResponse, LeadResponse, LeadUpdate
from app.services import leads as service

router = APIRouter(prefix="/leads", tags=["Leads"])

@router.get("", response_model=LeadListResponse, summary="Search, filter, sort, and paginate leads")
def list_leads(db: DbSession, pagination: Page,
               search: str | None = Query(None, max_length=150),
               status: LeadStatus | None = None,
               location: str | None = Query(None, max_length=200),
               sort_by: Literal["created_at", "updated_at", "name", "budget", "status", "preferred_location"] = "created_at",
               sort_order: Literal["asc", "desc"] = "desc"):
    return service.list_leads(db, page=pagination.page, page_size=pagination.page_size,
        search=search, status=status, location=location, sort_by=sort_by, sort_order=sort_order)

@router.post("", response_model=LeadResponse, status_code=201, summary="Create a lead; shared phone numbers are allowed")
def create_lead(payload: LeadCreate, db: DbSession):
    return service.create_lead(db, payload)

@router.get("/{lead_id}", response_model=LeadResponse, summary="Retrieve a lead by UUID")
def get_lead(lead_id: UUID, db: DbSession):
    return service.get_lead(db, lead_id)

@router.patch("/{lead_id}", response_model=LeadResponse, summary="Update supplied fields; null clears optional fields")
def update_lead(lead_id: UUID, payload: LeadUpdate, db: DbSession):
    return service.update_lead(db, lead_id, payload)

@router.delete("/{lead_id}", status_code=204, summary="Delete a lead only when it has no related records")
def delete_lead(lead_id: UUID, db: DbSession):
    service.delete_lead(db, lead_id)
    return Response(status_code=204)
