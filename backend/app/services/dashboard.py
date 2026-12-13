from app.services.access import owned
from datetime import datetime
from zoneinfo import ZoneInfo
from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session
from app.models import FollowUp, Lead, SiteVisit
from app.models.enums import FollowUpStatus, LeadStatus, VisitStatus

def now_in_india():
    return datetime.now(ZoneInfo("Asia/Kolkata"))

def get_stats(db: Session):
    now = now_in_india()
    lead_counts = dict(db.execute(select(Lead.status, func.count()).where(owned(db, Lead)).group_by(Lead.status)).all())
    visit_counts = dict(db.execute(select(SiteVisit.status, func.count()).where(owned(db, SiteVisit)).group_by(SiteVisit.status)).all())
    followup_counts = dict(db.execute(select(FollowUp.status, func.count()).where(owned(db, FollowUp)).group_by(FollowUp.status)).all())
    upcoming = and_(
        SiteVisit.status.in_([VisitStatus.SCHEDULED, VisitStatus.RESCHEDULED]),
        or_(SiteVisit.visit_date > now.date(),
            and_(SiteVisit.visit_date == now.date(), SiteVisit.visit_time >= now.time().replace(tzinfo=None))))
    return {
        "total_leads": sum(lead_counts.values()),
        "new_leads": lead_counts.get(LeadStatus.NEW, 0),
        "contacted_leads": lead_counts.get(LeadStatus.CONTACTED, 0),
        "interested_leads": lead_counts.get(LeadStatus.INTERESTED, 0),
        "converted_leads": lead_counts.get(LeadStatus.CONVERTED, 0),
        "lost_leads": lead_counts.get(LeadStatus.LOST, 0),
        "total_visits": sum(visit_counts.values()),
        "upcoming_visits": db.scalar(select(func.count()).select_from(SiteVisit).where(upcoming, owned(db, SiteVisit))) or 0,
        "completed_visits": visit_counts.get(VisitStatus.COMPLETED, 0),
        "cancelled_visits": visit_counts.get(VisitStatus.CANCELLED, 0),
        "pending_followups": followup_counts.get(FollowUpStatus.PENDING, 0),
        "completed_followups": followup_counts.get(FollowUpStatus.COMPLETED, 0),
        "recent_leads": db.scalars(select(Lead).where(owned(db, Lead)).order_by(Lead.created_at.desc(), Lead.id).limit(5)).all(),
        "upcoming_site_visits": db.scalars(select(SiteVisit).where(upcoming, owned(db, SiteVisit)).order_by(
            SiteVisit.visit_date, SiteVisit.visit_time, SiteVisit.id).limit(5)).all(),
    }
