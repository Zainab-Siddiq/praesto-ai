"""
SQLAlchemy ORM models for relief resources, volunteers, and coordinator-approved assignments.

Tables defined here:
- `resources`
- `volunteers`
- `assignments`
"""

from sqlalchemy import JSON, Boolean, Column, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import relationship as sa_relationship
from sqlalchemy.sql import func

from app.database.session import Base


class Resource(Base):
    """Relief supply inventory item tracked deterministically by the backend."""

    __tablename__ = "resources"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    category = Column(String, nullable=False)
    quantity = Column(Integer, nullable=False)
    available_quantity = Column(Integer, nullable=False)
    location = Column(String, nullable=True)
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


class Volunteer(Base):
    """Registered/seeded relief volunteer record."""

    __tablename__ = "volunteers"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    phone = Column(String, nullable=True)
    # JSON array of skill tags (e.g. ["first_aid", "search_rescue"])
    skills = Column(JSON, nullable=False, default=list)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    availability = Column(Boolean, default=True, nullable=False)
    # Status values: "available", "assigned", "unavailable"
    status = Column(String, default="available", nullable=False)


class Assignment(Base):
    """
    Links a case to a suggested/approved volunteer and/or resource allocation.

    AI may suggest pending assignments, but ONLY a human coordinator can approve them.
    """

    __tablename__ = "assignments"

    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(
        Integer,
        ForeignKey("emergency_cases.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    volunteer_id = Column(
        Integer,
        ForeignKey("volunteers.id", ondelete="SET NULL"),
        nullable=True,
    )
    resource_id = Column(
        Integer,
        ForeignKey("resources.id", ondelete="SET NULL"),
        nullable=True,
    )
    # Quantity of the resource requested/allocated (0 if volunteer-only assignment)
    quantity = Column(Integer, default=0, nullable=False)

    # Status values: "pending", "approved", "rejected", "completed"
    status = Column(String, default="pending", nullable=False)

    # Coordinator user ID who approved the assignment (null while pending)
    approved_by = Column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    case = sa_relationship("EmergencyCase", back_populates="assignments")
    volunteer = sa_relationship("Volunteer")
    resource = sa_relationship("Resource")
    approver = sa_relationship("User")
