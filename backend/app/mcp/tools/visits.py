from app.mcp.common import ToolSpec, list_data, record_data
from app.mcp.schemas import ListVisitsArguments, ScheduleVisitArguments, UpdateVisitArguments
from app.schemas.visit import SiteVisitCreate, SiteVisitResponse, SiteVisitUpdate
from app.services import visits as service

def schedule_visit(session, arguments):
    payload = SiteVisitCreate.model_validate(arguments.model_dump())
    return record_data(SiteVisitResponse, service.create_visit(session, payload))

def list_visits(session, arguments):
    page = service.list_visits(session, visit_date=arguments.visit_date, status=arguments.status,
        lead_id=arguments.lead_id, page_size=arguments.limit, offset=arguments.offset)
    return list_data(SiteVisitResponse, page, arguments)

def update_visit(session, arguments):
    updates = SiteVisitUpdate.model_validate(arguments.model_dump(exclude_unset=True, exclude={"visit_id"}))
    return record_data(SiteVisitResponse, service.update_visit(session, arguments.visit_id, updates))

TOOLS = [
    ToolSpec("schedule_visit", "Schedule a property visit for an existing lead UUID. Use YYYY-MM-DD and local Indian HH:MM[:SS] time without an offset. The persisted visit defaults to Scheduled.",
             ScheduleVisitArguments, schedule_visit),
    ToolSpec("list_visits", "Retrieve actual site visits, optionally filtered by lead UUID, status or visit_date. Dates/times are Asia/Kolkata wall-clock values; returns limit/offset pagination and parent lead IDs.",
             ListVisitsArguments, list_visits, read_only=True),
    ToolSpec("update_visit", "Update or reschedule a saved visit by UUID. Supplied fields alone change; changing its date/time marks Rescheduled unless status is supplied. Use Completed or Cancelled to change visit status.",
             UpdateVisitArguments, update_visit),
]
