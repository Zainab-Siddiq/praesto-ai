"""
SQLAlchemy ORM model for role-elevation requests (`role_requests` table).

Public self-registration always creates a `citizen`. Requesting a privileged role
(coordinator or volunteer) creates a PENDING RoleRequest that an existing coordinator
must approve before the user's role is upgraded. This mirrors a real system and
prevents self-granted privilege escalation.
"""

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import relationship as sa_relationship
from sqlalchemy.sql import func

from app.database.session import Base


class RoleRequest(Base):
    """A citizen's request to be elevated to a privileged role, pending approval."""

    __tablename__ = "role_requests"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Requested elevated role: "coordinator" | "volunteer"
    requested_role = Column(String, nullable=False)

    # Lifecycle: "pending" | "approved" | "rejected"
    status = Column(String, nullable=False, default="pending")

    # Coordinator who reviewed the request (null while pending)
    reviewed_by = Column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)

    # Two FKs to `users`, so foreign_keys must be explicit.
    user = sa_relationship("User", foreign_keys=[user_id])
    reviewer = sa_relationship("User", foreign_keys=[reviewed_by])
