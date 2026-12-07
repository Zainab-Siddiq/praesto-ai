"""
SQLAlchemy ORM model linking a volunteer `User` account to a `Volunteer` record
(`volunteer_links` table).

Why this table exists:
The `users` table holds login identities & roles, while the `volunteers` table holds
the operational relief profile (skills, location, availability) that `assignments`
reference. A person who signs up and is approved as a `volunteer` needs both: this
join table maps one user account to exactly one volunteer profile.

It is a NEW table (never an ALTER of existing tables), so `Base.metadata.create_all`
adds it cleanly without touching data already in `users` or `volunteers`.
"""

from sqlalchemy import Column, DateTime, ForeignKey, Integer
from sqlalchemy.orm import relationship as sa_relationship
from sqlalchemy.sql import func

from app.database.session import Base


class VolunteerLink(Base):
    """One-to-one link between a volunteer `User` account and a `Volunteer` profile."""

    __tablename__ = "volunteer_links"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    volunteer_id = Column(
        Integer,
        ForeignKey("volunteers.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    user = sa_relationship("User")
    volunteer = sa_relationship("Volunteer")
