from app.services.access import owned
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import SiteVisit
from app.models.enums import VisitStatus
from app.services.common import create_record, delete_record, get_record, paginate, update_record
from app.services.leads import get_lead

def get_visit(db: Session, visit_id):
    return get_record(db, SiteVisit, visit_id, "Site visit")

def create_visit(db: Session, payload):
    get_lead(db, payload.lead_id)
    return create_record(db, SiteVisit, payload)

def update_visit(db: Session, visit_id, payload):
    record = get_visit(db, visit_id)
    changes = payload.model_dump(exclude_unset=True)
    if "lead_id" in changes:
        get_lead(db, changes["lead_id"])
    if "status" not in changes and any(key in changes and changes[key] != getattr(record, key)
                                        for key in ("visit_date", "visit_time")):
        changes["status"] = VisitStatus.RESCHEDULED
    return update_record(db, record, changes)

def delete_visit(db: Session, visit_id):
    delete_record(db, get_visit(db, visit_id))

def list_visits(db: Session, *, page=1, page_size=20, visit_date=None, status=None, lead_id=None, offset=None):
    statement = select(SiteVisit).where(owned(db, SiteVisit))
    for value, column in [(visit_date, SiteVisit.visit_date), (status, SiteVisit.status), (lead_id, SiteVisit.lead_id)]:
        if value is not None:
            statement = statement.where(column == value)
    return paginate(db, statement.order_by(SiteVisit.visit_date, SiteVisit.visit_time, SiteVisit.id), page, page_size, offset=offset)
