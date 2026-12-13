from datetime import date, datetime, time, timezone
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, Date, Enum, ForeignKey, Index, Integer, Numeric, String, Text, Time, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database.base import Base
from app.database.types import UTCDateTime
from app.models.enums import FollowUpStatus, LeadStatus, VisitStatus

def utcnow():
    return datetime.now(timezone.utc)

def status_type(enum, name):
    return Enum(enum, name=name, native_enum=False, create_constraint=True,
                validate_strings=True, values_callable=lambda cls: [item.value for item in cls])

class Record:
    id: Mapped[UUID] = mapped_column(Uuid(), primary_key=True, default=uuid4)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow, server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow, onupdate=utcnow, server_default=func.now(), nullable=False)

class Lead(Record, Base):
    __tablename__ = "leads"
    __table_args__ = (
        CheckConstraint("budget IS NULL OR budget > 0", name="positive_budget"),
        CheckConstraint("bedrooms IS NULL OR bedrooms >= 0", name="nonnegative_bedrooms"),
        Index("ix_leads_status", "status"),
        Index("ix_leads_preferred_location", "preferred_location"),
        Index("ix_leads_name", "name"),
        Index("ix_leads_phone", "phone"),
        Index("ix_leads_created_at", "created_at"),
    )
    owner_id: Mapped[UUID | None] = mapped_column(Uuid(), ForeignKey("users.id", name="fk_leads_owner_id_users"), nullable=True, index=True)
    name: Mapped[str] = mapped_column(String(150))
    phone: Mapped[str] = mapped_column(String(16))
    email: Mapped[str | None] = mapped_column(String(254))
    budget: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    property_type: Mapped[str] = mapped_column(String(100))
    preferred_location: Mapped[str] = mapped_column(String(200))
    bedrooms: Mapped[int | None] = mapped_column(Integer)
    source: Mapped[str | None] = mapped_column(String(100))
    status: Mapped[LeadStatus] = mapped_column(status_type(LeadStatus, "lead_status"), default=LeadStatus.NEW, server_default="New")
    notes: Mapped[str | None] = mapped_column(Text)
    visits: Mapped[list["SiteVisit"]] = relationship(back_populates="lead", passive_deletes="all")
    followups: Mapped[list["FollowUp"]] = relationship(back_populates="lead", passive_deletes="all")

class SiteVisit(Record, Base):
    __tablename__ = "site_visits"
    __table_args__ = (
        Index("ix_site_visits_lead_id", "lead_id"),
        Index("ix_site_visits_visit_date", "visit_date"),
        Index("ix_site_visits_status_visit_date_visit_time", "status", "visit_date", "visit_time"),
    )
    lead_id: Mapped[UUID] = mapped_column(ForeignKey("leads.id", ondelete="RESTRICT"), nullable=False)
    property_name: Mapped[str] = mapped_column(String(200))
    property_location: Mapped[str] = mapped_column(String(200))
    visit_date: Mapped[date] = mapped_column(Date)
    visit_time: Mapped[time] = mapped_column(Time)
    status: Mapped[VisitStatus] = mapped_column(status_type(VisitStatus, "visit_status"), default=VisitStatus.SCHEDULED, server_default="Scheduled")
    notes: Mapped[str | None] = mapped_column(Text)
    lead: Mapped[Lead] = relationship(back_populates="visits")

class FollowUp(Record, Base):
    __tablename__ = "followups"
    __table_args__ = (
        Index("ix_followups_lead_id", "lead_id"),
        Index("ix_followups_status_due_date", "status", "due_date"),
    )
    lead_id: Mapped[UUID] = mapped_column(ForeignKey("leads.id", ondelete="RESTRICT"), nullable=False)
    title: Mapped[str] = mapped_column(String(200))
    due_date: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)
    status: Mapped[FollowUpStatus] = mapped_column(status_type(FollowUpStatus, "followup_status"), default=FollowUpStatus.PENDING, server_default="Pending")
    notes: Mapped[str | None] = mapped_column(Text)
    lead: Mapped[Lead] = relationship(back_populates="followups")
