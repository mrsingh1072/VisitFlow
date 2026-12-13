from uuid import UUID
from app.models.enums import FollowUpStatus
from app.schemas.common import InputSchema, Notes, PatchSchema, RecordResponse, Text200, UTCInput

class FollowUpCreate(InputSchema):
    model_config = {"json_schema_extra": {"examples": [{"lead_id": "123e4567-e89b-42d3-a456-426614174000", "title": "Discuss property options", "due_date": "2027-01-15T10:00:00+05:30"}]}}
    lead_id: UUID
    title: Text200
    due_date: UTCInput
    status: FollowUpStatus = FollowUpStatus.PENDING
    notes: Notes | None = None

class FollowUpUpdate(PatchSchema):
    nonnullable = frozenset({"lead_id", "title", "due_date", "status"})
    lead_id: UUID | None = None
    title: Text200 | None = None
    due_date: UTCInput | None = None
    status: FollowUpStatus | None = None
    notes: Notes | None = None

class FollowUpResponse(RecordResponse):
    lead_id: UUID
    title: str
    due_date: UTCInput
    status: FollowUpStatus
    notes: str | None

class FollowUpListResponse(InputSchema):
    items: list[FollowUpResponse]
    total: int
    page: int
    page_size: int
