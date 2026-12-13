from pydantic import BaseModel
from app.schemas.lead import LeadResponse
from app.schemas.visit import SiteVisitResponse

class DashboardResponse(BaseModel):
    total_leads: int
    new_leads: int
    contacted_leads: int
    interested_leads: int
    converted_leads: int
    lost_leads: int
    total_visits: int
    upcoming_visits: int
    completed_visits: int
    cancelled_visits: int
    pending_followups: int
    completed_followups: int
    recent_leads: list[LeadResponse]
    upcoming_site_visits: list[SiteVisitResponse]
