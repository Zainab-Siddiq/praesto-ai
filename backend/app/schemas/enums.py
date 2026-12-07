"""Shared enums and frozen constants used across API schemas and DB models."""

from enum import Enum


class PriorityLevel(str, Enum):
    """
    Frozen priority enum shared identically across:
    - M1 (PostgreSQL + FastAPI)
    - M2 (LangGraph AI output)
    - M4 (Coordinator Dashboard UI)
    """

    P1 = "P1"          # Critical: reported immediate threat to life
    P2 = "P2"          # High: serious, needs urgent review
    P3 = "P3"          # Moderate: assistance needed, no immediate threat
    P4 = "P4"          # Low: non-urgent request
    UNKNOWN = "Unknown"  # Insufficient information to recommend a level


class CaseStatus(str, Enum):
    """Deterministic lifecycle states for an emergency case."""

    NEW = "new"
    IN_REVIEW = "in_review"
    ASSIGNED = "assigned"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    CLOSED = "closed"


class UserRole(str, Enum):
    """Platform authorization roles enforced server-side."""

    CITIZEN = "citizen"
    COORDINATOR = "coordinator"
    VOLUNTEER = "volunteer"


class AssignmentStatus(str, Enum):
    """Lifecycle states for a resource/volunteer assignment."""

    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    COMPLETED = "completed"


class RoleRequestStatus(str, Enum):
    """Lifecycle states for a role-elevation request."""

    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class VolunteerStage(str, Enum):
    """
    Volunteer-reported progress on a coordinator-APPROVED assignment.

    This is the field-response lifecycle a volunteer drives themselves; it never
    changes inventory or approves anything (that stays coordinator-only).
    """

    ACCEPTED = "accepted"
    DECLINED = "declined"
    EN_ROUTE = "en_route"
    ON_SCENE = "on_scene"
    COMPLETED = "completed"
