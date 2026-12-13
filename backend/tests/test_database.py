from datetime import date, datetime, time, timezone
from uuid import UUID, uuid4
from io import StringIO
import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from sqlalchemy import delete, inspect, select, text
from sqlalchemy.exc import IntegrityError, OperationalError
from app.database.base import Base
from app.database.session import get_db
from app.main import app
from app.models import FollowUp, Lead, SiteVisit
from app.services.common import commit_record

def test_migration_schema_matches_models_and_relationships(database):
    engine, _, _ = database
    inspector = inspect(engine)
    assert set(inspector.get_table_names()) == {"leads", "site_visits", "followups", "alembic_version", "users", "auth_sessions", "auth_throttles"}
    for table in ("site_visits", "followups"):
        fk = inspector.get_foreign_keys(table)
        assert fk[0]["referred_table"] == "leads" and fk[0]["options"]["ondelete"] == "RESTRICT"
    with engine.connect() as conn:
        assert conn.scalar(text("SELECT version_num FROM alembic_version")) == "0002"
        assert conn.scalar(text("PRAGMA foreign_keys")) == 1
        assert compare_metadata(MigrationContext.configure(conn, opts={"compare_type": True}), Base.metadata) == []

def test_persistence_across_engine_sessions(client, make_visit, make_followup, database):
    visit = make_visit()
    followup = make_followup(lead_id=visit["lead_id"])
    engine, factory, _ = database
    engine.dispose()
    with factory() as session:
        lead = session.get(Lead, UUID(visit["lead_id"]))
        assert lead.name == "Priya Sharma"
        assert [item.id for item in lead.visits] == [UUID(visit["id"])]
        assert [item.id for item in lead.followups] == [UUID(followup["id"])]
        assert lead.created_at.tzinfo is not None
        assert lead.followups[0].due_date.utcoffset().total_seconds() == 0

@pytest.mark.parametrize("kind", ["visit", "followup"])
def test_database_rejects_orphans_and_rolls_back_entire_transaction(database, kind):
    _, factory, _ = database
    with factory() as session:
        session.add(Lead(name="Must rollback", phone="9876543210", property_type="Apartment", preferred_location="Guntur"))
        if kind == "visit":
            bad = SiteVisit(lead_id=uuid4(), property_name="A", property_location="B", visit_date=date(2027,1,1), visit_time=time(10))
        else:
            bad = FollowUp(lead_id=uuid4(), title="Call", due_date=datetime.now(timezone.utc))
        session.add(bad)
        with pytest.raises(IntegrityError):
            commit_record(session, bad)
        assert session.scalar(select(Lead.id)) is None
        assert not session.in_transaction() or session.is_active
        good = Lead(name="Recovered", phone="9876543210", property_type="Apartment", preferred_location="Guntur")
        session.add(good)
        commit_record(session, good)
    with factory() as session:
        assert session.scalar(select(Lead.name)) == "Recovered"

def test_database_restricts_parent_deletion(client, make_visit, database):
    visit = make_visit()
    _, factory, _ = database
    with factory() as session:
        with pytest.raises(IntegrityError):
            session.execute(delete(Lead).where(Lead.id == UUID(visit["lead_id"])))
            session.commit()
        session.rollback()
        assert session.get(SiteVisit, UUID(visit["id"])) is not None

def test_migration_roundtrip_isolated_empty_database(database):
    engine, _, config = database
    engine.dispose()
    command.downgrade(config, "base")
    assert inspect(engine).get_table_names() == ["alembic_version"]
    command.upgrade(config, "head")
    assert {"leads", "site_visits", "followups"} <= set(inspect(engine).get_table_names())
    command.check(config)

def test_postgresql_migration_sql_compiles_without_server(database):
    _, _, config = database
    output = StringIO()
    config.attributes["database_url"] = "postgresql+psycopg://localhost/visitflow"
    config.output_buffer = output
    command.upgrade(config, "head", sql=True)
    sql = output.getvalue()
    assert "CREATE TABLE leads" in sql and "CREATE TABLE site_visits" in sql and "CREATE TABLE followups" in sql
    assert "UUID" in sql and "TIMESTAMP WITH TIME ZONE" in sql

def test_database_failure_response_is_sanitized(client):
    def unavailable_db():
        raise OperationalError("SELECT secret", {}, Exception("private-password"), connection_invalidated=True)
        yield
    app.dependency_overrides[get_db] = unavailable_db
    response = client.get("/api/leads", headers={"Origin": "http://localhost:5173"})
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "database_unavailable"
    assert "private-password" not in response.text and "SELECT secret" not in response.text
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"
