from collections.abc import Generator
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool
from app.core.config import get_settings

def build_engine(database_url: str) -> Engine:
    url = make_url(database_url)
    sqlite = url.get_backend_name() == "sqlite"
    options = {"pool_pre_ping": True, "hide_parameters": True}
    if sqlite:
        options["connect_args"] = {"check_same_thread": False, "timeout": 10}
        if url.database in (None, "", ":memory:"):
            options["poolclass"] = StaticPool
    else:
        options["connect_args"] = {"connect_timeout": 5}
    result = create_engine(url, **options)
    if sqlite:
        @event.listens_for(result, "connect")
        def configure_sqlite(connection, _record):
            cursor = connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()
    return result

engine = build_engine(get_settings().database_url)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

def get_db() -> Generator[Session, None, None]:
    """Services own commits; every failed request rolls back and closes."""
    with SessionLocal() as session:
        try:
            yield session
        except Exception:
            session.rollback()
            raise
