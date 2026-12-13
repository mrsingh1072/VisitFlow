from app.services.access import owned
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import FollowUp
from app.services.common import create_record, delete_record, get_record, paginate, update_record
from app.services.leads import get_lead

def get_followup(db: Session, followup_id):
    return get_record(db, FollowUp, followup_id, "Follow-up")

def create_followup(db: Session, payload):
    get_lead(db, payload.lead_id)
    return create_record(db, FollowUp, payload)

def update_followup(db: Session, followup_id, payload):
    record = get_followup(db, followup_id)
    changes = payload.model_dump(exclude_unset=True)
    if "lead_id" in changes:
        get_lead(db, changes["lead_id"])
    return update_record(db, record, changes)

def delete_followup(db: Session, followup_id):
    delete_record(db, get_followup(db, followup_id))

def list_followups(db: Session, *, page=1, page_size=20, status=None, lead_id=None, offset=None):
    statement = select(FollowUp).where(owned(db, FollowUp))
    if status is not None:
        statement = statement.where(FollowUp.status == status)
    if lead_id is not None:
        statement = statement.where(FollowUp.lead_id == lead_id)
    return paginate(db, statement.order_by(FollowUp.due_date, FollowUp.id), page, page_size, offset=offset)
