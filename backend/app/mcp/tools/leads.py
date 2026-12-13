from app.mcp.common import ToolSpec, list_data, record_data
from app.mcp.schemas import ListLeadsArguments, UpdateLeadArguments
from app.schemas.lead import LeadCreate, LeadResponse, LeadUpdate
from app.services import leads as service

def create_lead(session, arguments):
    return record_data(LeadResponse, service.create_lead(session, arguments))

def list_leads(session, arguments):
    page = service.list_leads(session, search=arguments.search, status=arguments.status,
        location=arguments.preferred_location, page_size=arguments.limit, offset=arguments.offset)
    return list_data(LeadResponse, page, arguments)

def update_lead(session, arguments):
    updates = LeadUpdate.model_validate(arguments.model_dump(exclude_unset=True, exclude={"lead_id"}))
    return record_data(LeadResponse, service.update_lead(session, arguments.lead_id, updates))

TOOLS = [
    ToolSpec("create_lead", "Create and persist a real estate enquiry. Provide name, phone, property type and preferred location; optional budget must be positive. Returns the saved UUID and details.",
             LeadCreate, create_lead),
    ToolSpec("list_leads", "Find saved leads by literal name/phone search, status or preferred location. Returns actual records and limit/offset pagination; use this before updating an unknown lead ID.",
             ListLeadsArguments, list_leads, read_only=True),
    ToolSpec("update_lead", "Update an existing lead by UUID. Only supplied fields change; null clears optional fields. Missing records and invalid fields return tool errors.",
             UpdateLeadArguments, update_lead),
]
