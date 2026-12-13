"""Both HTTP and stdio resolve a revocable, account-bound MCP token."""
from contextvars import ContextVar
from anyio import to_thread
from starlette.responses import JSONResponse
from app.services.auth import user_for_token
from app.core.errors import ServiceError
from sqlalchemy.exc import SQLAlchemyError

http_actor=ContextVar("visitflow_mcp_actor",default=None)

class MCPAuthentication:
    def __init__(self,app,session_factory):
        self.app=app
        self.factory=session_factory
    async def __call__(self,scope,receive,send):
        if scope["type"]!="http":
            return await self.app(scope,receive,send)
        headers={k.decode("latin-1").lower():v.decode("latin-1") for k,v in scope.get("headers",[])}
        value=headers.get("authorization","")
        token=value[7:] if value.startswith("Bearer ") else ""
        def resolve():
            with self.factory() as db:
                return user_for_token(db,token,"mcp").id
        try:
            user_id=await to_thread.run_sync(resolve)
        except ServiceError:
            response=JSONResponse({"error":{"code":"authentication_required","message":"A valid private MCP token is required","details":[]}},
                status_code=401,headers={"WWW-Authenticate":"Bearer","Cache-Control":"no-store"})
            return await response(scope,receive,send)
        except SQLAlchemyError:
            response=JSONResponse({"error":{"code":"database_unavailable","message":"Database unavailable or schema not initialized","details":[]}},status_code=503)
            return await response(scope,receive,send)
        marker=http_actor.set(user_id)
        try: await self.app(scope,receive,send)
        finally: http_actor.reset(marker)
