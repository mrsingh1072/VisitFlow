from app.services.access import owned
import re
from sqlalchemy import or_, select
from sqlalchemy.orm import Session
from app.core.errors import ServiceError
from app.models import FollowUp, Lead, SiteVisit
from app.services.common import create_record, delete_record, get_record, paginate, update_record

def get_lead(db: Session, lead_id):
    return get_record(db, Lead, lead_id, "Lead")

def create_lead(db: Session, payload):
    return create_record(db, Lead, payload)

def update_lead(db: Session, lead_id, payload):
    return update_record(db, get_lead(db, lead_id), payload.model_dump(exclude_unset=True))

def delete_lead(db: Session, lead_id):
    record = get_lead(db, lead_id)
    if (db.scalar(select(SiteVisit.id).where(SiteVisit.lead_id == lead_id).limit(1)) or
        db.scalar(select(FollowUp.id).where(FollowUp.lead_id == lead_id).limit(1))):
        raise ServiceError(409, "related_records", "Delete related visits and follow-ups before deleting this lead")
    delete_record(db, record)

def list_leads(db: Session, *, page=1, page_size=20, search=None, status=None, location=None,
               sort_by="created_at", sort_order="desc", offset=None):
    statement = select(Lead).where(owned(db, Lead))
    if search and search.strip():
        term = search.strip()
        phone_term = re.sub(r"[ ()-]", "", term)
        matches = [Lead.name.icontains(term, autoescape=True)]
        if phone_term:
            matches.append(Lead.phone.icontains(phone_term, autoescape=True))
        statement = statement.where(or_(*matches))
    if status is not None:
        statement = statement.where(Lead.status == status)
    if location and location.strip():
        statement = statement.where(Lead.preferred_location.icontains(location.strip(), autoescape=True))
    if sort_by not in {"created_at", "updated_at", "name", "budget", "status", "preferred_location"} or sort_order not in {"asc", "desc"}:
        raise ServiceError(400, "invalid_sort", "Unsupported sort field or direction")
    column = getattr(Lead, sort_by)
    order = column.asc() if sort_order == "asc" else column.desc()
    return paginate(db, statement.order_by(order.nulls_last(), Lead.id.asc()), page, page_size, offset=offset)
