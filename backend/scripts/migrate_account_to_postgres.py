"""Safe, atomic, one-time migration of one VisitFlow account and its CRM data from SQLite to PostgreSQL."""
import argparse
import os
from pathlib import Path
import sqlite3
import sys

BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))

from sqlalchemy import create_engine, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError, SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.database.session import build_engine
from app.models import FollowUp, Lead, SiteVisit, User

EXPECTED_ALEMBIC_REVISION = "0002"


def normalize_target_url(raw_url: str) -> str:
    value = raw_url.strip()
    if not value:
        raise SystemExit("TARGET_DATABASE_URL is required. No databases modified.")
    try:
        url = make_url(value)
    except (ArgumentError, ValueError):
        raise SystemExit("TARGET_DATABASE_URL is not a valid SQLAlchemy URL. No databases modified.") from None
    if url.drivername in ("postgres", "postgresql"):
        url = url.set(drivername="postgresql+psycopg")
    if url.drivername not in ("sqlite", "postgresql+psycopg"):
        raise SystemExit("TARGET_DATABASE_URL must use PostgreSQL (psycopg) or SQLite. No databases modified.")
    return url.render_as_string(hide_password=False)


def open_readonly_sqlite(source_path: Path):
    if not source_path.exists():
        raise SystemExit("Source SQLite database file not found. No databases modified.")
    resolved = source_path.resolve()
    engine = create_engine(
        "sqlite://",
        creator=lambda: sqlite3.connect(f"file:{resolved.as_posix()}?mode=ro", uri=True),
        hide_parameters=True,
    )
    return engine


def verify_target_revision(target_db: Session) -> None:
    try:
        versions = target_db.scalars(text("SELECT version_num FROM alembic_version")).all()
    except SQLAlchemyError:
        raise SystemExit("Target database is missing alembic_version table. Run migrations first.") from None
    if versions != [EXPECTED_ALEMBIC_REVISION]:
        raise SystemExit(
            f"Target database migration revision must be {EXPECTED_ALEMBIC_REVISION} "
            f"(found {versions or 'none'}). Run migrations first."
        )


def load_source_bundle(source_db: Session, email: str):
    normalized_email = email.strip().casefold()
    user = source_db.scalar(select(User).where(User.email == normalized_email))
    if user is None:
        raise SystemExit("Source account not found in SQLite. No databases modified.")
    leads = list(source_db.scalars(select(Lead).where(Lead.owner_id == user.id).order_by(Lead.created_at.asc())).all())
    lead_ids = [lead.id for lead in leads]
    visits = (
        list(source_db.scalars(select(SiteVisit).where(SiteVisit.lead_id.in_(lead_ids)).order_by(SiteVisit.created_at.asc())).all())
        if lead_ids
        else []
    )
    followups = (
        list(source_db.scalars(select(FollowUp).where(FollowUp.lead_id.in_(lead_ids)).order_by(FollowUp.created_at.asc())).all())
        if lead_ids
        else []
    )
    return user, leads, visits, followups


def check_target_conflicts(target_db: Session, user: User, leads: list[Lead], visits: list[SiteVisit], followups: list[FollowUp]) -> list[str]:
    conflicts: list[str] = []
    if target_db.scalar(select(User.id).where(User.email == user.email)) is not None:
        conflicts.append(f"User email already exists in target: {user.email}")
    if target_db.get(User, user.id) is not None:
        conflicts.append(f"User UUID already exists in target: {user.id}")

    for lead in leads:
        if target_db.get(Lead, lead.id) is not None:
            conflicts.append(f"Lead UUID already exists in target: {lead.id}")
    for visit in visits:
        if target_db.get(SiteVisit, visit.id) is not None:
            conflicts.append(f"SiteVisit UUID already exists in target: {visit.id}")
    for followup in followups:
        if target_db.get(FollowUp, followup.id) is not None:
            conflicts.append(f"FollowUp UUID already exists in target: {followup.id}")
    return conflicts


def clone_user(src: User) -> User:
    return User(
        id=src.id,
        email=src.email,
        name=src.name,
        password_hash=src.password_hash,
        created_at=src.created_at,
        updated_at=src.updated_at,
    )


def clone_lead(src: Lead) -> Lead:
    return Lead(
        id=src.id,
        owner_id=src.owner_id,
        name=src.name,
        phone=src.phone,
        email=src.email,
        budget=src.budget,
        property_type=src.property_type,
        preferred_location=src.preferred_location,
        bedrooms=src.bedrooms,
        source=src.source,
        status=src.status,
        notes=src.notes,
        created_at=src.created_at,
        updated_at=src.updated_at,
    )


def clone_visit(src: SiteVisit) -> SiteVisit:
    return SiteVisit(
        id=src.id,
        lead_id=src.lead_id,
        property_name=src.property_name,
        property_location=src.property_location,
        visit_date=src.visit_date,
        visit_time=src.visit_time,
        status=src.status,
        notes=src.notes,
        created_at=src.created_at,
        updated_at=src.updated_at,
    )


def clone_followup(src: FollowUp) -> FollowUp:
    return FollowUp(
        id=src.id,
        lead_id=src.lead_id,
        title=src.title,
        due_date=src.due_date,
        status=src.status,
        notes=src.notes,
        created_at=src.created_at,
        updated_at=src.updated_at,
    )


def run_migration(*, source_path: Path, target_url: str, email: str, apply: bool) -> dict:
    normalized_target = normalize_target_url(target_url)
    source_engine = open_readonly_sqlite(source_path)
    target_engine = build_engine(normalized_target)
    try:
        with sessionmaker(bind=source_engine, expire_on_commit=False)() as source_db:
            user, leads, visits, followups = load_source_bundle(source_db, email)

        with sessionmaker(bind=target_engine, autoflush=False, expire_on_commit=False)() as target_db:
            verify_target_revision(target_db)
            conflicts = check_target_conflicts(target_db, user, leads, visits, followups)
            summary = {
                "email": user.email,
                "user_id": str(user.id),
                "leads": len(leads),
                "visits": len(visits),
                "followups": len(followups),
                "conflicts": conflicts,
                "applied": False,
            }
            if conflicts:
                raise SystemExit("Conflict detected; aborting without changes:\n- " + "\n- ".join(conflicts))
            if not apply:
                return summary

            try:
                target_db.add(clone_user(user))
                target_db.flush()
                for lead in leads:
                    target_db.add(clone_lead(lead))
                target_db.flush()
                for visit in visits:
                    target_db.add(clone_visit(visit))
                for followup in followups:
                    target_db.add(clone_followup(followup))
                target_db.commit()
                summary["applied"] = True
                return summary
            except Exception as exc:
                target_db.rollback()
                raise SystemExit(f"Migration failed ({type(exc).__name__}); transaction rolled back.") from None
    finally:
        source_engine.dispose()
        target_engine.dispose()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--email", required=True, help="Account email to migrate from local SQLite")
    parser.add_argument(
        "--source",
        type=Path,
        default=BACKEND_ROOT / "visitflow.db",
        help="Path to local SQLite database (opened read-only)",
    )
    parser.add_argument(
        "--target-env",
        default="TARGET_DATABASE_URL",
        help="Environment variable holding the target database URL",
    )
    parser.add_argument("--apply", action="store_true", help="Commit migration; default is read-only dry-run")
    args = parser.parse_args()

    target_url = os.environ.get(args.target_env, "")
    summary = run_migration(source_path=args.source, target_url=target_url, email=args.email, apply=args.apply)
    mode = "APPLIED" if summary["applied"] else "DRY-RUN (no changes written)"
    print(
        f"[{mode}] account={summary['email']} user_id={summary['user_id']} "
        f"leads={summary['leads']} visits={summary['visits']} followups={summary['followups']}"
    )


if __name__ == "__main__":
    main()
