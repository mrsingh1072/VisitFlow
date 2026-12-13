from uuid import UUID
from app.models.enums import VisitStatus
from app.schemas.common import CalendarDate, InputSchema, LocalTime, Notes, PatchSchema, RecordResponse, Text200

class SiteVisitCreate(InputSchema):
    model_config = {"json_schema_extra": {"examples": [{"lead_id": "123e4567-e89b-42d3-a456-426614174000", "property_name": "River View", "property_location": "Vijayawada", "visit_date": "2027-01-15", "visit_time": "11:00"}]}}
    lead_id: UUID
    property_name: Text200
    property_location: Text200
    visit_date: CalendarDate
    visit_time: LocalTime
    status: VisitStatus = VisitStatus.SCHEDULED
    notes: Notes | None = None

class SiteVisitUpdate(PatchSchema):
    nonnullable = frozenset({"lead_id", "property_name", "property_location", "visit_date", "visit_time", "status"})
    lead_id: UUID | None = None
    property_name: Text200 | None = None
    property_location: Text200 | None = None
    visit_date: CalendarDate | None = None
    visit_time: LocalTime | None = None
    status: VisitStatus | None = None
    notes: Notes | None = None

class SiteVisitResponse(RecordResponse):
    lead_id: UUID
    property_name: str
    property_location: str
    visit_date: CalendarDate
    visit_time: LocalTime
    status: VisitStatus
    notes: str | None

class SiteVisitListResponse(InputSchema):
    items: list[SiteVisitResponse]
    total: int
    page: int
    page_size: int
