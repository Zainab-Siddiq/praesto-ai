"""
SQLAlchemy ORM models for emergency cases, incident details, and locations.

Tables defined here:
- `emergency_cases`
- `incident_details`
- `locations`

Design principle (M1 Guide):
Legitimately unknown fields MUST remain nullable (`None` / NULL in PostgreSQL)
rather than guessing or inventing values.
"""

from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship as sa_relationship
from sqlalchemy.sql import func

from app.database.session import Base


class EmergencyCase(Base):
    """Core emergency case record (single source of truth for case state)."""

    __tablename__ = "emergency_cases"

    id = Column(Integer, primary_key=True, index=True)
    # Human-readable unique code (e.g., RF-2026-0001) generated on creation
    case_code = Column(String, unique=True, index=True, nullable=False)

    # Category can be null if not yet classified (e.g., "fire", "medical", "flood")
    category = Column(String, nullable=True)
    description = Column(Text, nullable=False)

    # Frozen priority enum shared across M1, M2, M4:
    # "P1", "P2", "P3", "P4", "Unknown"
    priority = Column(String, default="Unknown", nullable=False)

    # Case lifecycle status: "new", "in_review", "assigned", "in_progress", "resolved", "closed"
    status = Column(String, default="new", nullable=False)

    # Unknown count must stay NULL (never guessed)
    people_affected = Column(Integer, nullable=True)

    # Explicit citizen consent gate: coordinators only see cases where is_shared=True
    is_shared = Column(Boolean, default=False, nullable=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # Relationships to child tables
    incident_details = sa_relationship(
        "IncidentDetail",
        back_populates="case",
        uselist=False,
        cascade="all, delete-orphan",
    )
    locations = sa_relationship(
        "Location",
        back_populates="case",
        cascade="all, delete-orphan",
    )
    timeline_events = sa_relationship(
        "TimelineEvent",
        back_populates="case",
        cascade="all, delete-orphan",
        order_by="TimelineEvent.created_at",
    )
    assignments = sa_relationship(
        "Assignment",
        back_populates="case",
        cascade="all, delete-orphan",
    )


class IncidentDetail(Base):
    """Structured medical/situational details tied 1-to-1 with an emergency case."""

    __tablename__ = "incident_details"

    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(
        Integer,
        ForeignKey("emergency_cases.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )

    # All incident fields are nullable because reporters often lack full details
    age = Column(Integer, nullable=True)
    # Using `sa_relationship` import alias so this column name does not shadow ORM relationship()
    relationship = Column(String, nullable=True)
    conscious = Column(Boolean, nullable=True)
    breathing = Column(Boolean, nullable=True)
    bleeding = Column(Boolean, nullable=True)
    injury = Column(String, nullable=True)
    additional_information = Column(Text, nullable=True)

    case = sa_relationship("EmergencyCase", back_populates="incident_details")


class Location(Base):
    """Location metadata for an emergency case with explicit user-sharing flag."""

    __tablename__ = "locations"

    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(
        Integer,
        ForeignKey("emergency_cases.id", ondelete="CASCADE"),
        nullable=False,
    )

    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    address = Column(String, nullable=True)

    # True only when the citizen explicitly consented to share their location
    shared_by_user = Column(Boolean, default=False, nullable=False)

    case = sa_relationship("EmergencyCase", back_populates="locations")
