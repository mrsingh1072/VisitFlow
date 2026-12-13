from collections.abc import Callable
from dataclasses import dataclass
import json
import logging
from typing import Any

from mcp.types import CallToolResult, TextContent, Tool, ToolAnnotations
from pydantic import BaseModel, ValidationError
from sqlalchemy.exc import IntegrityError, OperationalError, SQLAlchemyError
from sqlalchemy.orm import Session
from app.core.errors import ServiceError
from app.mcp.schemas import ToolResponse

logger = logging.getLogger(__name__)

@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    arguments: type[BaseModel]
    handler: Callable[[Session, Any], dict]
    read_only: bool = False

    def discovery(self) -> Tool:
        return Tool(name=self.name, description=self.description,
            input_schema=self.arguments.model_json_schema(),
            output_schema=ToolResponse.model_json_schema(),
            annotations=ToolAnnotations(read_only_hint=self.read_only,
                destructive_hint=not self.read_only,
                idempotent_hint=self.read_only, open_world_hint=False))

def result(data=None, *, code=None, message=None, details=None):
    payload = ToolResponse(success=code is None, data=data,
        error=None if code is None else {"code": code, "message": message, "details": details or []})
    body = payload.model_dump(mode="json")
    return CallToolResult(content=[TextContent(type="text", text=json.dumps(body, ensure_ascii=False))],
                          structured_content=body, is_error=not payload.success)

def execute(spec: ToolSpec, arguments: dict, session_factory):
    """One synchronous worker owns its session, validation, service call and serialization."""
    try:
        payload = spec.arguments.model_validate(arguments)
        with session_factory() as session:
            from app.mcp.auth import http_actor
            from app.core.config import get_settings
            from app.services.auth import user_for_token
            if http_actor.get() is not None:
                session.info["actor_id"] = http_actor.get()
            elif not session.info.get("actor_id"):
                session.info["actor_id"] = user_for_token(session, get_settings().mcp_token.get_secret_value(), "mcp").id
            try:
                data = spec.handler(session, payload)
            except Exception:
                session.rollback()
                raise
        return result(data)
    except ValidationError as exc:
        details = [{"location": list(item["loc"]), "message": item["msg"], "type": item["type"]}
                   for item in exc.errors(include_input=False, include_context=False, include_url=False)]
        return result(code="validation_error", message="Tool input validation failed", details=details)
    except ServiceError as exc:
        return result(code=exc.code, message=exc.message)
    except IntegrityError:
        return result(code="database_conflict", message="Change conflicts with existing records or constraints")
    except OperationalError:
        return result(code="database_unavailable",
            message="Database unavailable or schema not initialized. Check configuration and apply migrations.")
    except SQLAlchemyError as exc:
        logger.error("MCP database operation failed: %s (%s)", spec.name, type(exc).__name__)
        return result(code="database_error", message="The database operation could not be completed")
    except Exception as exc:
        # Do not send/log driver text, SQL, submitted values, or environment secrets.
        logger.error("MCP operation failed: %s (%s)", spec.name, type(exc).__name__)
        return result(code="internal_error", message="The tool operation could not be completed")

def record_data(model, record):
    return model.model_validate(record).model_dump(mode="json")

def list_data(model, page, arguments):
    items = [record_data(model, record) for record in page["items"]]
    return {"items": items, "total": page["total"], "limit": arguments.limit,
            "offset": arguments.offset, "has_more": arguments.offset + len(items) < page["total"]}
