"""
SQLAlchemy ORM model for platform users (`users` table).

Supported roles (enforced server-side):
- citizen
- coordinator
- volunteer
"""

from sqlalchemy import Column, DateTime, Integer, String
from sqlalchemy.sql import func

from app.database.session import Base


class User(Base):
    """Represents a RescueFlow AI user with an explicit authorization role."""

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=True)
    phone = Column(String, nullable=True)

    # Allowed roles: "citizen", "coordinator", "volunteer"
    role = Column(String, nullable=False, default="citizen")

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
