"""Password hashing, opaque revocable tokens, and account-scoped session identity."""
from datetime import datetime,timedelta,timezone
import hashlib
import secrets
from sqlalchemy import delete,select
from pwdlib import PasswordHash
from pwdlib.exceptions import UnknownHashError
from app.core.errors import ServiceError
from app.models.auth import AuthSession,AuthThrottle,User

passwords=PasswordHash.recommended()
# Equal-cost password verification for unknown email addresses, never a login credential.
DUMMY_HASH=passwords.hash(secrets.token_urlsafe(32))
COOKIE_NAME="visitflow_session"
WEB_SECONDS=12*60*60

def now(): return datetime.now(timezone.utc)
def digest(token): return hashlib.sha256(token.encode("utf-8")).hexdigest()

def user_for_token(db,token,kind):
    if not token or not 20<=len(token)<=256:
        raise ServiceError(401,"authentication_required","Please sign in to continue")
    session=db.get(AuthSession,digest(token))
    if session is None or session.kind!=kind or session.expires_at<=now():
        raise ServiceError(401,"authentication_required","Your session has expired. Please sign in again")
    user=db.get(User,session.user_id)
    if user is None: raise ServiceError(401,"authentication_required","Please sign in to continue")
    return user

def issue_session(db,user,kind="web"):
    token=secrets.token_urlsafe(32)
    record=AuthSession(token_hash=digest(token),user_id=user.id,kind=kind,
        expires_at=now()+timedelta(seconds=WEB_SECONDS) if kind=="web" else now()+timedelta(days=30))
    db.add(record)
    db.commit()
    return token,record.expires_at

def throttle(db,label,email,host,limit):
    key=digest(label+":"+email+":"+host)
    record=db.get(AuthThrottle,key)
    if record is None:
        record=AuthThrottle(key=key,attempts=0,expires_at=now()+timedelta(minutes=15))
        db.add(record)
    elif record.expires_at<=now():
        record.attempts=0;record.expires_at=now()+timedelta(minutes=15)
    if record.attempts>=limit:
        raise ServiceError(429,"too_many_attempts","Too many attempts. Please try again in 15 minutes")
    record.attempts+=1
    db.commit()
    return record

def register(db,payload,host):
    throttle(db,"register","",host,60)
    if db.scalar(select(User.id).where(User.email==payload.email)):
        raise ServiceError(409,"account_exists","An account with this email already exists")
    user=User(email=payload.email,name=payload.name,password_hash=passwords.hash(payload.password))
    db.add(user)
    try: db.commit()
    except Exception:
        db.rollback()
        # A concurrent registration can race the uniqueness check.
        if db.scalar(select(User.id).where(User.email==payload.email)):
            raise ServiceError(409,"account_exists","An account with this email already exists") from None
        raise
    return user

def login(db,payload,host):
    attempt=throttle(db,"login",payload.email,host,10)
    user=db.scalar(select(User).where(User.email==payload.email))
    try: valid,updated=passwords.verify_and_update(payload.password,user.password_hash if user else DUMMY_HASH)
    except UnknownHashError: valid,updated=False,None
    if not user or not valid:
        raise ServiceError(401,"invalid_credentials","Email or password is incorrect")
    attempt.attempts=0
    if updated:
        user.password_hash=updated
    db.commit()
    return user

def revoke_web_sessions(db,user):
    """Browser logout leaves independently managed MCP credentials intact."""
    db.execute(delete(AuthSession).where(AuthSession.user_id==user.id, AuthSession.kind=="web"))
    db.commit()
