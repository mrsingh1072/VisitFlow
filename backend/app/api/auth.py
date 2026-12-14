from typing import Annotated
from urllib.parse import urlsplit
from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy import delete
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.core.config import get_settings
from app.core.errors import ServiceError
from app.models.auth import AuthSession
from app.schemas.auth import Credentials,Register,UserPublic
from app.services import auth as service

router=APIRouter(prefix="/api/auth",tags=["Accounts"])
RawDb=Annotated[Session,Depends(get_db)]

def _allowed_origins(request: Request) -> set[str]:
    return {get_settings().frontend_url, str(request.base_url).rstrip("/")}


def _is_valid_origin(origin: str) -> bool:
    if not origin or origin == "null":
        return False
    parsed = urlsplit(origin)
    return (
        parsed.scheme in ("http", "https")
        and bool(parsed.netloc)
        and not parsed.path
        and not parsed.query
        and not parsed.fragment
        and not parsed.username
        and not parsed.password
    )


def safe_origin(request: Request):
    allowed = _allowed_origins(request)
    raw_origin = request.headers.get("origin")
    if raw_origin is not None:
        origin = raw_origin.strip()
        if not _is_valid_origin(origin) or origin not in allowed:
            raise ServiceError(403, "untrusted_origin", "This request origin is not allowed")
        return

    sec_fetch_site = (request.headers.get("sec-fetch-site") or "").strip().lower()
    if sec_fetch_site == "cross-site":
        raise ServiceError(403, "untrusted_origin", "Cross-site account requests require a trusted origin")

    referer = request.headers.get("referer")
    if referer is not None:
        parsed = urlsplit(referer.strip())
        if parsed.scheme not in ("http", "https") or not parsed.netloc or parsed.username or parsed.password:
            raise ServiceError(403, "untrusted_origin", "This request origin is not allowed")
        if f"{parsed.scheme}://{parsed.netloc}" not in allowed:
            raise ServiceError(403, "untrusted_origin", "This request origin is not allowed")

def signed_user(request:Request,db:RawDb):
    user=service.user_for_token(db,request.cookies.get(service.COOKIE_NAME),"web")
    if request.method not in ("GET","HEAD","OPTIONS"): safe_origin(request)
    return user

CurrentUser=Annotated[UserPublic,Depends(signed_user)]

def authenticated_db(db:RawDb,user:CurrentUser):
    db.info["actor_id"]=user.id
    return db

def cookie_settings() -> dict:
    is_prod = get_settings().app_env == "production"
    return {
        "path": "/",
        "secure": is_prod,
        "httponly": True,
        "samesite": "none" if is_prod else "lax",
    }


def web_response(response, user, token):
    response.headers["Cache-Control"] = "no-store"
    response.set_cookie(service.COOKIE_NAME, token, max_age=service.WEB_SECONDS, **cookie_settings())
    return {"user": UserPublic.model_validate(user)}

@router.post("/register",status_code=201)
def register(payload:Register,request:Request,response:Response,db:RawDb):
    safe_origin(request)
    user=service.register(db,payload,request.client.host if request.client else "local")
    token,_=service.issue_session(db,user)
    return web_response(response,user,token)

@router.post("/login")
def login(payload:Credentials,request:Request,response:Response,db:RawDb):
    safe_origin(request)
    user=service.login(db,payload,request.client.host if request.client else "local")
    token,_=service.issue_session(db,user)
    return web_response(response,user,token)

@router.get("/me")
def me(response:Response,user:CurrentUser):
    response.headers["Cache-Control"]="no-store"
    return {"user":UserPublic.model_validate(user)}

@router.post("/logout",status_code=204)
def logout(request:Request,response:Response,db:RawDb):
    safe_origin(request)
    try:
        user=service.user_for_token(db,request.cookies.get(service.COOKIE_NAME),"web")
        service.revoke_web_sessions(db,user)
    except ServiceError:
        pass  # An expired/revoked cookie can still be cleared safely.
    response.delete_cookie(service.COOKIE_NAME, **cookie_settings())
    response.headers["Cache-Control"] = "no-store"

@router.post("/mcp-token",status_code=201)
def mcp_token(response:Response,db:RawDb,user:CurrentUser):
    db.execute(delete(AuthSession).where(AuthSession.user_id==user.id,AuthSession.kind=="mcp"))
    token,expires=service.issue_session(db,user,"mcp")
    response.headers["Cache-Control"]="no-store"
    return {"token":token,"expires_at":expires,"message":"Store privately in the MCP server process environment. Revoke in Settings to disconnect Claude; browser logout does not revoke this token."}

@router.delete("/mcp-token",status_code=204)
def revoke_mcp(db:RawDb,user:CurrentUser):
    db.execute(delete(AuthSession).where(AuthSession.user_id==user.id,AuthSession.kind=="mcp"))
    db.commit()
