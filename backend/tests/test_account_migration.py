"""Tests for safe, atomic one-time account migration from SQLite to target database."""
from datetime import date, datetime, time, timezone
from decimal import Decimal
import os
from pathlib import Path
import subprocess
import sys
from uuid import uuid4

from alembic import command
from alembic.config import Config
import pytest
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app.database.session import build_engine
from app.models import FollowUp, Lead, SiteVisit, User
from app.models.enums import FollowUpStatus, LeadStatus, VisitStatus
from app.services.auth import passwords
from scripts import migrate_account_to_postgres as migrator

BACKEND_ROOT = Path(__file__).resolve().parents[1]
PLAINTEXT_PASSWORD = "VisitFlow Migration Test Password 99!"


def _alembic_upgrade(database_url: str, revision: str = "head"):
    config = Config(str(BACKEND_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_ROOT / "migrations"))
    config.attributes["database_url"] = database_url
    command.upgrade(config, revision)


def _seed_source(db_path: Path):
    url = f"sqlite:///{db_path.as_posix()}"
    _alembic_upgrade(url, "head")
    engine = build_engine(url)
    user_id = uuid4()
    lead_id = uuid4()
    second_lead_id = uuid4()
    visit_id = uuid4()
    followup_id = uuid4()
    created = datetime(2026, 12, 13, 11, 3, 49, tzinfo=timezone.utc)
    updated = datetime(2026, 12, 13, 12, 0, 0, tzinfo=timezone.utc)
    pw_hash = passwords.hash(PLAINTEXT_PASSWORD)

    try:
        with sessionmaker(bind=engine)() as db:
            db.add(User(
                id=user_id, email="saurabhk01@gmail.com", name="saurabh kumar",
                password_hash=pw_hash, created_at=created, updated_at=updated,
            ))
            db.flush()
            db.add(Lead(
                id=lead_id, owner_id=user_id, name="VisitFlow Connection Check",
                phone="9000000000", budget=Decimal("5000000.00"), property_type="Apartment",
                preferred_location="Guntur", status=LeadStatus.CONTACTED,
                created_at=created, updated_at=updated,
            ))
            db.add(Lead(
                id=second_lead_id, owner_id=user_id, name="MCP Test Customer",
                phone="9876543210", property_type="Villa",
                preferred_location="Vijayawada", status=LeadStatus.NEW,
                created_at=created, updated_at=updated,
            ))
            db.flush()
            db.add(SiteVisit(
                id=visit_id, lead_id=lead_id, property_name="Demo apartment",
                property_location="Guntur", visit_date=date(2027, 1, 15),
                visit_time=time(11, 30), status=VisitStatus.RESCHEDULED,
                created_at=created, updated_at=updated,
            ))
            db.add(FollowUp(
                id=followup_id, lead_id=lead_id, title="Demo verification call",
                due_date=datetime(2027, 1, 15, 4, 30, tzinfo=timezone.utc),
                status=FollowUpStatus.PENDING, created_at=created, updated_at=updated,
            ))
            db.commit()
    finally:
        engine.dispose()
    return {
        "user_id": user_id, "lead_id": lead_id, "second_lead_id": second_lead_id,
        "visit_id": visit_id, "followup_id": followup_id,
        "password_hash": pw_hash, "created_at": created, "updated_at": updated,
    }


def test_dry_run_and_successful_migration_preserves_ids_hashes_and_relationships(tmp_path):
    source_db = tmp_path / "source.db"
    target_db = tmp_path / "target.db"
    target_url = f"sqlite:///{target_db.as_posix()}"

    seeded = _seed_source(source_db)
    _alembic_upgrade(target_url, "head")
    source_mtime_before = source_db.stat().st_mtime_ns

    # Default dry-run via CLI writes nothing and prints no secrets.
    env = {**os.environ, "TARGET_DATABASE_URL": target_url}
    dry = subprocess.run(
        [sys.executable, str(BACKEND_ROOT / "scripts/migrate_account_to_postgres.py"),
         "--email", "saurabhk01@gmail.com", "--source", str(source_db)],
        cwd=BACKEND_ROOT, env=env, capture_output=True, text=True, timeout=20,
    )
    assert dry.returncode == 0, dry.stderr
    assert "DRY-RUN" in dry.stdout
    assert "leads=2 visits=1 followups=1" in dry.stdout
    assert seeded["password_hash"] not in dry.stdout + dry.stderr
    assert target_url not in dry.stdout + dry.stderr

    target_engine = build_engine(target_url)
    try:
        with sessionmaker(bind=target_engine)() as db:
            assert db.scalars(select(User)).all() == []

        # Explicit --apply migrates atomically.
        applied = subprocess.run(
            [sys.executable, str(BACKEND_ROOT / "scripts/migrate_account_to_postgres.py"),
             "--email", "saurabhk01@gmail.com", "--source", str(source_db), "--apply"],
            cwd=BACKEND_ROOT, env=env, capture_output=True, text=True, timeout=20,
        )
        assert applied.returncode == 0, applied.stderr
        assert "APPLIED" in applied.stdout
        assert seeded["password_hash"] not in applied.stdout + applied.stderr

        with sessionmaker(bind=target_engine)() as db:
            user = db.scalar(select(User).where(User.email == "saurabhk01@gmail.com"))
            assert user is not None
            assert user.id == seeded["user_id"]
            assert user.password_hash == seeded["password_hash"]
            assert passwords.verify(PLAINTEXT_PASSWORD, user.password_hash)
            assert user.created_at == seeded["created_at"]
            assert user.updated_at == seeded["updated_at"]

            leads = list(db.scalars(select(Lead).where(Lead.owner_id == user.id)).all())
            assert {lead.id for lead in leads} == {seeded["lead_id"], seeded["second_lead_id"]}
            visits = list(db.scalars(select(SiteVisit)).all())
            assert len(visits) == 1 and visits[0].id == seeded["visit_id"] and visits[0].lead_id == seeded["lead_id"]
            followups = list(db.scalars(select(FollowUp)).all())
            assert len(followups) == 1 and followups[0].id == seeded["followup_id"] and followups[0].lead_id == seeded["lead_id"]
    finally:
        target_engine.dispose()

    assert source_db.stat().st_mtime_ns == source_mtime_before


def test_aborts_on_duplicate_email_or_uuid_conflicts_without_overwriting(tmp_path):
    source_db = tmp_path / "source.db"
    target_db = tmp_path / "target.db"
    target_url = f"sqlite:///{target_db.as_posix()}"

    seeded = _seed_source(source_db)
    _alembic_upgrade(target_url, "head")
    target_engine = build_engine(target_url)
    existing_hash = passwords.hash("Existing production password 123!")

    try:
        with sessionmaker(bind=target_engine)() as db:
            db.add(User(
                id=uuid4(), email="saurabhk01@gmail.com", name="Existing Prod User",
                password_hash=existing_hash,
            ))
            db.commit()

        with pytest.raises(SystemExit, match="Conflict detected"):
            migrator.run_migration(source_path=source_db, target_url=target_url, email="saurabhk01@gmail.com", apply=True)

        with sessionmaker(bind=target_engine)() as db:
            user = db.scalar(select(User).where(User.email == "saurabhk01@gmail.com"))
            assert user.name == "Existing Prod User"
            assert user.password_hash == existing_hash
            assert db.scalars(select(Lead)).all() == []
    finally:
        target_engine.dispose()


def test_aborts_when_target_migration_revision_is_not_head(tmp_path):
    source_db = tmp_path / "source.db"
    target_db = tmp_path / "target.db"
    target_url = f"sqlite:///{target_db.as_posix()}"

    _seed_source(source_db)
    _alembic_upgrade(target_url, "0001")

    with pytest.raises(SystemExit, match="migration revision"):
        migrator.run_migration(source_path=source_db, target_url=target_url, email="saurabhk01@gmail.com", apply=False)


def test_atomic_rollback_on_mid_migration_error(tmp_path, monkeypatch):
    source_db = tmp_path / "source.db"
    target_db = tmp_path / "target.db"
    target_url = f"sqlite:///{target_db.as_posix()}"

    _seed_source(source_db)
    _alembic_upgrade(target_url, "head")

    def boom(_src):
        raise RuntimeError("Simulated write failure mid-transaction")

    monkeypatch.setattr(migrator, "clone_followup", boom)

    with pytest.raises(SystemExit, match="rolled back"):
        migrator.run_migration(source_path=source_db, target_url=target_url, email="saurabhk01@gmail.com", apply=True)

    target_engine = build_engine(target_url)
    try:
        with sessionmaker(bind=target_engine)() as db:
            assert db.scalars(select(User)).all() == []
            assert db.scalars(select(Lead)).all() == []
            assert db.scalars(select(SiteVisit)).all() == []
            assert db.scalars(select(FollowUp)).all() == []
    finally:
        target_engine.dispose()
