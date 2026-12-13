from pydantic import EmailStr, Field
from app.models.enums import LeadStatus
from app.schemas.common import Bedrooms, Budget, InputSchema, Notes, PatchSchema, Phone, RecordResponse, Text100, Text150, Text200

class LeadCreate(InputSchema):
    model_config = {"json_schema_extra": {"examples": [{"name": "Priya Sharma", "phone": "+919876543210", "property_type": "Apartment", "preferred_location": "Vijayawada", "budget": "5000000.00"}]}}
    name: Text150
    phone: Phone
    email: EmailStr | None = Field(default=None, max_length=254)
    budget: Budget | None = None
    property_type: Text100
    preferred_location: Text200
    bedrooms: Bedrooms | None = None
    source: Text100 | None = None
    status: LeadStatus = LeadStatus.NEW
    notes: Notes | None = None

class LeadUpdate(PatchSchema):
    nonnullable = frozenset({"name", "phone", "property_type", "preferred_location", "status"})
    name: Text150 | None = None
    phone: Phone | None = None
    email: EmailStr | None = Field(default=None, max_length=254)
    budget: Budget | None = None
    property_type: Text100 | None = None
    preferred_location: Text200 | None = None
    bedrooms: Bedrooms | None = None
    source: Text100 | None = None
    status: LeadStatus | None = None
    notes: Notes | None = None

class LeadResponse(RecordResponse):
    name: str
    phone: str
    email: str | None
    budget: Budget | None
    property_type: str
    preferred_location: str
    bedrooms: int | None
    source: str | None
    status: LeadStatus
    notes: str | None

class LeadListResponse(InputSchema):
    items: list[LeadResponse]
    total: int
    page: int
    page_size: int
