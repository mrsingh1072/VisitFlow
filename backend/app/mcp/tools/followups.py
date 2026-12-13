from app.mcp.common import ToolSpec, list_data, record_data
from app.mcp.schemas import CreateFollowUpArguments, ListFollowUpsArguments
from app.schemas.followup import FollowUpCreate, FollowUpResponse
from app.services import followups as service

def create_followup(session, arguments):
    payload = FollowUpCreate.model_validate(arguments.model_dump())
    return record_data(FollowUpResponse, service.create_followup(session, payload))

def list_followups(session, arguments):
    page = service.list_followups(session, status=arguments.status, lead_id=arguments.lead_id,
                                 page_size=arguments.limit, offset=arguments.offset)
    return list_data(FollowUpResponse, page, arguments)

TOOLS = [
    ToolSpec("create_followup", "Only create a follow-up after the user supplies or confirms its exact due date, clock time and timezone. If the user only says tomorrow, ask for a time before calling; never assume 10 AM or derive it from a visit. Save a follow-up reminder for an existing lead UUID. due_date must include an explicit ISO 8601 offset, e.g. 2027-01-15T10:00:00+05:30. Defaults to Pending and returns UTC.",
             CreateFollowUpArguments, create_followup),
    ToolSpec("list_followups", "Read saved follow-ups filtered by lead UUID or status. Returns due dates in UTC, parent lead IDs, and limit/offset pagination. This tool reads records; it does not send notifications.",
             ListFollowUpsArguments, list_followups, read_only=True),
]
