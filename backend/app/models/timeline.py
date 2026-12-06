"""
SQLAlchemy ORM model for case timeline / audit log events (`timeline_events` table).
"""

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship as sa_relationship
from sqlalchemy.sql import func

from app.database.session import Base


class TimelineEvent(Base):
    """Immutable audit trail entry recording a key lifecycle action on a case."""

    __tablename__ = "timeline_events"

    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(
        Integer,
        ForeignKey("emergency_cases.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    event_type = Column(String, nullable=False)
    description = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    # Actor identifier (e.g. "citizen", "coordinator:1", "system"), nullable for anonymous actions
    created_by = Column(String, nullable=True)

    case = sa_relationship("EmergencyCase", back_populates="timeline_events")
