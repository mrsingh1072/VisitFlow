import os
from pathlib import Path
from uuid import uuid4
# Set safe test configuration before importing the application or cached settings.
os.environ["APP_ENV"] = "test"
os.environ["DATABASE_URL"] = "sqlite:///:memory:"

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker
from app.database.session import build_engine, get_db
from app.main import app
from auth_support import seed_account

BACKEND = Path(__file__).resolve().parents[1]

@pytest.fixture
def database(tmp_path):
    url = "sqlite:///" + (tmp_path / "isolated.db").as_posix()
    config = Config(str(BACKEND / "alembic.ini"))
    config.attributes["database_url"] = url
    command.upgrade(config, "head")
    engine = build_engine(url)
    factory = sessionmaker(bind=engine, expire_on_commit=False, autoflush=False)
    seed_account(factory)
    yield engine, factory, config
    engine.dispose()

@pytest.fixture
def client(database):
    _, factory, _ = database
    def isolated_db():
        with factory() as session:
            try:
                yield session
            except Exception:
                session.rollback()
                raise
    app.dependency_overrides[get_db] = isolated_db
    try:
        with TestClient(app, raise_server_exceptions=False, cookies={'visitflow_session': factory.kw['info']['web_token']}) as instance:
            yield instance
    finally:
        app.dependency_overrides.clear()

@pytest.fixture
def make_lead(client):
    def create(**changes):
        payload = {"name": "Priya Sharma", "phone": "+919876543210",
                   "property_type": "Apartment", "preferred_location": "Vijayawada",
                   "budget": "5000000.00", "email": "priya@example.com"}
        payload.update(changes)
        response = client.post("/api/leads", json=payload)
        assert response.status_code == 201, response.text
        return response.json()
    return create

@pytest.fixture
def make_visit(client, make_lead):
    def create(**changes):
        if "lead_id" not in changes:
            changes["lead_id"] = make_lead()["id"]
        payload = {"property_name": "River View", "property_location": "Vijayawada",
                   "visit_date": "2027-01-15", "visit_time": "11:00"}
        payload.update(changes)
        response = client.post("/api/visits", json=payload)
        assert response.status_code == 201, response.text
        return response.json()
    return create

@pytest.fixture
def make_followup(client, make_lead):
    def create(**changes):
        if "lead_id" not in changes:
            changes["lead_id"] = make_lead()["id"]
        payload = {"title": "Discuss options", "due_date": "2027-01-15T10:00:00+05:30"}
        payload.update(changes)
        response = client.post("/api/followups", json=payload)
        assert response.status_code == 201, response.text
        return response.json()
    return create
