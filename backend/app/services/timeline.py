"""
Timeline / Audit Logging Service (Phase 3 - Step 10).

Records every critical lifecycle action against an emergency case so
coordinators and auditors have a complete, chronological history.
"""

from typing import Optional

from sqlalchemy.orm import Session

from app.models.timeline import TimelineEvent


def write_event(
    db: Session,
    case_id: int,
    event_type: str,
    description: str,
    created_by: Optional[str] = None,
) -> TimelineEvent:
    """
    Persist an immutable timeline event for `case_id`.

    Note (Step 10 rule):
    - Do not log unnecessary sensitive personal information.
    - Never silently swallow errors; let DB failures propagate so audit
      integrity is never compromised.
    """
    event = TimelineEvent(
        case_id=case_id,
        event_type=event_type,
        description=description,
        created_by=created_by,
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    return event
