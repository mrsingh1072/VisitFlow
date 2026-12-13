from copy import deepcopy
from typing import Annotated, Any
from uuid import UUID
from pydantic import BaseModel, Field, StrictInt, create_model
from app.models.enums import FollowUpStatus, LeadStatus, VisitStatus
from app.schemas.common import CalendarDate, ErrorDetail, InputSchema
from app.schemas.lead import LeadUpdate
from app.schemas.visit import SiteVisitCreate, SiteVisitUpdate
from app.schemas.followup import FollowUpCreate

def subset_schema(name: str, source: type[BaseModel], names: list[str], **extra):
    """Copy existing field validation; preserve flat MCP argument names."""
    fields = {key: (source.model_fields[key].annotation, deepcopy(source.model_fields[key])) for key in names}
    return create_model(name, __base__=InputSchema, **fields, **extra)

class UpdateLeadArguments(LeadUpdate):
    lead_id: UUID

ScheduleVisitArguments = subset_schema("ScheduleVisitArguments", SiteVisitCreate,
    ["lead_id", "property_name", "property_location", "visit_date", "visit_time", "notes"])
UpdateVisitArguments = subset_schema("UpdateVisitArguments", SiteVisitUpdate,
    ["property_name", "property_location", "visit_date", "visit_time", "status", "notes"],
    visit_id=(UUID, ...))
CreateFollowUpArguments = subset_schema("CreateFollowUpArguments", FollowUpCreate,
    ["lead_id", "title", "due_date", "notes"])

class ListArguments(InputSchema):
    limit: Annotated[StrictInt, Field(ge=1, le=100, description="Maximum records to return, 1-100")] = 20
    offset: Annotated[StrictInt, Field(ge=0, le=1000000, description="Number of matching records to skip")] = 0

class ListLeadsArguments(ListArguments):
    search: Annotated[str, Field(max_length=150)] | None = None
    status: LeadStatus | None = None
    preferred_location: Annotated[str, Field(max_length=200)] | None = None

class ListVisitsArguments(ListArguments):
    lead_id: UUID | None = None
    status: VisitStatus | None = None
    visit_date: CalendarDate | None = None

class ListFollowUpsArguments(ListArguments):
    lead_id: UUID | None = None
    status: FollowUpStatus | None = None

class ToolResponse(BaseModel):
    success: bool
    data: dict[str, Any] | None
    error: ErrorDetail | None
