from app.core.errors import ServiceError
from app.models import Lead

def actor(db):
    user_id=db.info.get("actor_id")
    if not user_id:
        raise ServiceError(401,"authentication_required","Sign in or configure a valid private MCP token")
    return user_id

def owned(db,model):
    user_id=actor(db)
    return model.owner_id==user_id if model is Lead else model.lead.has(Lead.owner_id==user_id)
