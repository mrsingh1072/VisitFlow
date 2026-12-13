from alembic import context
from app.core.config import get_settings
from app.database.base import Base
from app.database.session import build_engine
from app.database.types import UTCDateTime
import app.models  # register all models

config = context.config
target_metadata = Base.metadata

def render_item(type_, obj, autogen_context):
    if type_ == "type" and isinstance(obj, UTCDateTime):
        return "sa.DateTime(timezone=True)"
    return False

url = config.attributes.get("database_url") or get_settings().database_url
if context.is_offline_mode():
    context.configure(url=url, target_metadata=target_metadata, literal_binds=True,
                      dialect_opts={"paramstyle": "named"}, compare_type=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    engine = build_engine(url)
    try:
        with engine.connect() as connection:
            context.configure(connection=connection, target_metadata=target_metadata,
                compare_type=True, render_as_batch=connection.dialect.name == "sqlite",
                render_item=render_item)
            with context.begin_transaction():
                context.run_migrations()
    finally:
        engine.dispose()
