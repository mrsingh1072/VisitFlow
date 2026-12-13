"""Both engines use migrated disposable databases, never application data."""
import os
from uuid import uuid4
import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker
from app.database.session import build_engine, get_db
from app.main import app
from auth_support import seed_account
from app.mcp.server import create_server
from pathlib import Path
BACKEND = Path(__file__).resolve().parents[2]

PG = os.environ.get("VISITFLOW_TEST_POSTGRES_URL")
if PG:
    url = make_url(PG)
    if (os.environ.get("VISITFLOW_TEST_POSTGRES_ISOLATED") != "1" or
        url.host != "127.0.0.1" or url.database != "visitflow_phase5" or url.username != "visitflow_test"):
        raise RuntimeError("Use scripts/run_integration.py to create an isolated PostgreSQL cluster")

@pytest.fixture(params=["sqlite"] + (["postgresql"] if PG else []))
def integrated_database(request, database):
    if request.param == "sqlite":
        yield database
        return
    schema = "vf_test_" + uuid4().hex
    admin = build_engine(PG)
    with admin.begin() as conn:
        conn.execute(text(f'CREATE SCHEMA "{schema}"'))
    url = make_url(PG).update_query_dict({"options": f"-csearch_path={schema}", "application_name": schema})
    rendered = url.render_as_string(hide_password=False)
    config = Config(str(BACKEND / "alembic.ini"))
    config.attributes["database_url"] = rendered
    engine = build_engine(rendered)
    try:
        command.upgrade(config, "head")
        factory = sessionmaker(bind=engine, expire_on_commit=False, autoflush=False)
        seed_account(factory)
        yield engine, factory, config
        with admin.connect() as conn:
            assert conn.scalar(text("SELECT count(*) FROM pg_stat_activity WHERE application_name=:name AND state='idle in transaction'"),
                               {"name": schema}) == 0
    finally:
        engine.dispose()
        with admin.begin() as conn:
            conn.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
        admin.dispose()

@pytest.fixture
def rest(integrated_database):
    def isolated():
        with integrated_database[1]() as session:
            try:
                yield session
            except Exception:
                session.rollback()
                raise
    app.dependency_overrides[get_db] = isolated
    try:
        with TestClient(app, raise_server_exceptions=False, cookies={'visitflow_session': integrated_database[1].kw['info']['web_token']}) as client:
            yield client
    finally:
        app.dependency_overrides.clear()

@pytest.fixture
def protocol(integrated_database):
    return create_server(integrated_database[1])
