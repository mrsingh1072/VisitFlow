from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError, OperationalError, SQLAlchemyError
from starlette.exceptions import HTTPException

class ServiceError(Exception):
    def __init__(self, status, code, message):
        self.status, self.code, self.message = status, code, message

def error(status, code, message, details=None, headers=None):
    return JSONResponse(status_code=status, headers=headers, content={
        "error": {"code": code, "message": message, "details": details or []}})

def register_handlers(app: FastAPI):
    @app.exception_handler(ServiceError)
    async def service_error(_request: Request, exc: ServiceError):
        return error(exc.status, exc.code, exc.message)

    @app.exception_handler(RequestValidationError)
    async def validation_error(_request: Request, exc: RequestValidationError):
        details = [{"location": list(item["loc"]), "message": item["msg"], "type": item["type"]}
                   for item in exc.errors()]
        return error(422, "validation_error", "Request validation failed", details)

    @app.exception_handler(HTTPException)
    async def http_error(_request: Request, exc: HTTPException):
        return error(exc.status_code, "http_error",
                     {404: "Resource not found", 405: "Method not allowed"}.get(exc.status_code, "Request could not be completed"),
                     headers=exc.headers)

    @app.exception_handler(IntegrityError)
    async def conflict(_request: Request, _exc: IntegrityError):
        return error(409, "database_conflict", "Change conflicts with existing records or constraints")

    @app.exception_handler(OperationalError)
    async def unavailable(_request: Request, _exc: OperationalError):
        return error(503, "database_unavailable", "Database unavailable or schema not initialized. Check configuration and apply migrations.")

    @app.exception_handler(SQLAlchemyError)
    async def database_error(_request: Request, _exc: SQLAlchemyError):
        return error(500, "database_error", "The database operation could not be completed")

    @app.exception_handler(Exception)
    async def internal(_request: Request, _exc: Exception):
        return error(500, "internal_error", "An unexpected error occurred")
