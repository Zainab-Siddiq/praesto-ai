"""
SQLAlchemy ORM model recording a volunteer's progress on an approved assignment
(`assignment_progress` table).

Why a log table instead of a column on `assignments`:
`Base.metadata.create_all` only creates MISSING tables; it never ALTERs an existing
one to add columns. Adding a new table keeps `python -m app.seed` working against a
live database with no manual migration. As a bonus, an append-only log gives a full,
auditable history of each volunteer step (accepted -> en_route -> on_scene -> completed),
and the current stage is simply the most recent row.

Coordinator-approved determinism is untouched: volunteers never change inventory or
approve anything here; they only report their own progress on work already approved.
"""

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship as sa_relationship
from sqlalchemy.sql import func

from app.database.session import Base


class AssignmentProgress(Base):
    """A single volunteer-reported step on an approved assignment."""

    __tablename__ = "assignment_progress"

    id = Column(Integer, primary_key=True, index=True)
    assignment_id = Column(
        Integer,
        ForeignKey("assignments.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    volunteer_id = Column(
        Integer,
        ForeignKey("volunteers.id", ondelete="SET NULL"),
        nullable=True,
    )

    # Stage values: "accepted" | "declined" | "en_route" | "on_scene" | "completed"
    stage = Column(String, nullable=False)
    note = Column(Text, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    assignment = sa_relationship("Assignment")
