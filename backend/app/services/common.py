from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from app.core.errors import ServiceError
from app.services.access import actor, owned
from app.models import Lead

def get_record(db: Session, model, identifier, label):
    record = db.scalar(select(model).where(model.id == identifier, owned(db, model)))
    if record is None:
        raise ServiceError(404, "not_found", f"{label} not found")
    return record

def commit_record(db: Session, record=None):
    try:
        db.commit()
        if record is not None:
            db.refresh(record)
        return record
    except SQLAlchemyError:
        db.rollback()
        raise

def create_record(db: Session, model, payload):
    data = payload.model_dump()
    if model is Lead:
        data['owner_id'] = actor(db)
    record = model(**data)
    db.add(record)
    return commit_record(db, record)

def update_record(db: Session, record, changes):
    if not changes:
        raise ServiceError(400, "empty_update", "Supply at least one field to update")
    for key, value in changes.items():
        setattr(record, key, value)
    return commit_record(db, record)

def delete_record(db: Session, record):
    db.delete(record)
    commit_record(db)

def paginate(db: Session, statement, page, page_size, *, offset=None):
    if type(page) is not int or not 1 <= page <= 100000 or type(page_size) is not int or not 1 <= page_size <= 100:
        raise ServiceError(400, "invalid_pagination", "Use page 1-100000 and page_size 1-100")
    if offset is not None and (type(offset) is not int or not 0 <= offset <= 1000000):
        raise ServiceError(400, "invalid_pagination", "Use offset 0-1000000")
    start = (page - 1) * page_size if offset is None else offset
    total = db.scalar(select(func.count()).select_from(statement.order_by(None).subquery())) or 0
    records = db.scalars(statement.offset(start).limit(page_size)).all()
    return {"items": records, "total": total, "page": page, "page_size": page_size}
