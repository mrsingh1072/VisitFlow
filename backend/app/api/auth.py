from typing import Annotated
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

def safe_origin(request:Request):
    origin=request.headers.get("origin")
    if origin and origin.rstrip("/") not in {get_settings().frontend_url, str(request.base_url).rstrip("/")} :
        raise ServiceError(403,"untrusted_origin","This request origin is not allowed")
    if request.headers.get("sec-fetch-site")=="cross-site":
        raise ServiceError(403,"untrusted_origin","Cross-site account requests are not allowed")

def signed_user(request:Request,db:RawDb):
    user=service.user_for_token(db,request.cookies.get(service.COOKIE_NAME),"web")
    if request.method not in ("GET","HEAD","OPTIONS"): safe_origin(request)
    return user

CurrentUser=Annotated[UserPublic,Depends(signed_user)]

def authenticated_db(db:RawDb,user:CurrentUser):
    db.info["actor_id"]=user.id
    return db

def web_response(response,user,token):
    response.headers["Cache-Control"]="no-store"
    response.set_cookie(service.COOKIE_NAME,token,max_age=service.WEB_SECONDS,path="/",
        secure=get_settings().app_env=="production",httponly=True,samesite="lax")
    return {"user":UserPublic.model_validate(user)}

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
        service.revoke_all(db,user)
    except ServiceError:
        pass  # An expired/revoked cookie can still be cleared safely.
    response.delete_cookie(service.COOKIE_NAME,path="/",
        secure=get_settings().app_env=="production",httponly=True,samesite="lax")
    response.headers["Cache-Control"]="no-store"

@router.post("/mcp-token",status_code=201)
def mcp_token(response:Response,db:RawDb,user:CurrentUser):
    db.execute(delete(AuthSession).where(AuthSession.user_id==user.id,AuthSession.kind=="mcp"))
    token,expires=service.issue_session(db,user,"mcp")
    response.headers["Cache-Control"]="no-store"
    return {"token":token,"expires_at":expires,"message":"Store privately in the MCP server process environment. Logout revokes this token."}

@router.delete("/mcp-token",status_code=204)
def revoke_mcp(db:RawDb,user:CurrentUser):
    db.execute(delete(AuthSession).where(AuthSession.user_id==user.id,AuthSession.kind=="mcp"))
    db.commit()
