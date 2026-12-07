"""
Citizen Emergency Endpoints (Phase 2 - Steps 6 & 8).

Endpoints:
- POST /api/emergency/analyze
- POST /api/emergency/create
- GET  /api/emergency/{id}
- POST /api/emergency/{id}/share
- GET  /api/emergency/{id}/timeline
"""

from datetime import datetime, timezone
from typing import List, Optional
from uuid import uuid4

from fastapi import APIRouter, Body, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.database.session import get_db
from app.models.emergency import EmergencyCase, IncidentDetail, Location
from app.models.timeline import TimelineEvent
from app.schemas.emergency import (
    AnalyzeRequest,
    AnalyzeResponse,
    CaseOut,
    CreateCaseIn,
    ShareCaseIn,
    ShareCaseOut,
    TimelineEventOut,
)
from app.services.ai import AIWorkflowError, run_emergency_workflow
from app.services.timeline import write_event

router = APIRouter(prefix="/api/emergency", tags=["Emergency (Citizen)"])


def _generate_case_code() -> str:
    """Generate a unique human-readable case code (e.g., RF-2026-A1B2C3)."""
    year = datetime.now(timezone.utc).year
    return f"RF-{year}-{uuid4().hex[:6].upper()}"


def _load_case_or_404(db: Session, case_id: int) -> EmergencyCase:
    """Fetch a full EmergencyCase with relationships, or raise 404."""
    case = (
        db.query(EmergencyCase)
        .options(
            joinedload(EmergencyCase.incident_details),
            joinedload(EmergencyCase.locations),
            joinedload(EmergencyCase.assignments),
            joinedload(EmergencyCase.timeline_events),
        )
        .filter(EmergencyCase.id == case_id)
        .first()
    )
    if case is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Emergency case {case_id} not found",
        )
    return case


@router.post("/analyze", response_model=AnalyzeResponse)
def analyze_emergency(
    payload: AnalyzeRequest,
    db: Session = Depends(get_db),
) -> AnalyzeResponse:
    """
    Analyze a citizen's emergency message via the `services/ai.py` integration seam.
    On AI failure, returns a controlled 502 error and never fabricates data.
    If `case_id` is supplied, logs `case_analyzed` to the case timeline.
    """
    context = {
        "location": payload.location.model_dump() if payload.location else None,
        "case_id": payload.case_id,
    }
    try:
        raw_result = run_emergency_workflow(payload.message, context)
        result = AnalyzeResponse.model_validate(raw_result)
    except AIWorkflowError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="AI workflow returned an invalid or unavailable response.",
        ) from exc

    if payload.case_id is not None:
        case = db.get(EmergencyCase, payload.case_id)
        if case is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Emergency case {payload.case_id} not found",
            )
        write_event(
            db=db,
            case_id=case.id,
            event_type="case_analyzed",
            description=f"Case analyzed with recommended priority {result.priority.value}",
            created_by="system",
        )

    return result


@router.post("/create", response_model=CaseOut, status_code=status.HTTP_201_CREATED)
def create_emergency_case(
    payload: CreateCaseIn,
    db: Session = Depends(get_db),
) -> CaseOut:
    """
    Persist a new emergency case, optional incident details, and optional location.
    Cases default to `is_shared=False` until explicit citizen consent via `/share`.
    """
    case = EmergencyCase(
        case_code=_generate_case_code(),
        category=payload.category,
        description=payload.description,
        priority=payload.priority.value,
        status="new",
        people_affected=payload.people_affected,
        is_shared=False,
    )
    db.add(case)
    db.flush()  # Obtain generated `case.id` before inserting child rows

    if payload.incident_details is not None:
        details = IncidentDetail(
            case_id=case.id,
            **payload.incident_details.model_dump(),
        )
        db.add(details)

    if payload.location is not None:
        loc = Location(
            case_id=case.id,
            **payload.location.model_dump(),
        )
        db.add(loc)

    db.commit()
    db.refresh(case)

    # Record initial lifecycle event (Step 10)
    write_event(
        db=db,
        case_id=case.id,
        event_type="case_created",
        description=f"Emergency case {case.case_code} created",
        created_by="citizen",
    )

    full_case = _load_case_or_404(db, case.id)
    return CaseOut.model_validate(full_case)


@router.get("/{case_id}", response_model=CaseOut)
def get_emergency_case(case_id: int, db: Session = Depends(get_db)) -> CaseOut:
    """Return the complete emergency case record including details, location, and timeline."""
    case = _load_case_or_404(db, case_id)
    return CaseOut.model_validate(case)


@router.post("/{case_id}/share", response_model=ShareCaseOut)
def share_emergency_case(
    case_id: int,
    payload: Optional[ShareCaseIn] = Body(default=None),
    db: Session = Depends(get_db),
) -> ShareCaseOut:
    """
    Enforce explicit citizen consent before making a case visible to coordinators.
    Optionally flips `shared_by_user=True` on attached location records.
    """
    if payload is None:
        payload = ShareCaseIn()

    if not payload.consent_given:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Explicit citizen consent (`consent_given=true`) is required to share a case.",
        )

    case = _load_case_or_404(db, case_id)
    case.is_shared = True

    location_shared = False
    if payload.share_location and case.locations:
        for loc in case.locations:
            loc.shared_by_user = True
        location_shared = True
    elif any(loc.shared_by_user for loc in case.locations):
        location_shared = True

    db.commit()
    db.refresh(case)

    write_event(
        db=db,
        case_id=case.id,
        event_type="case_shared",
        description=(
            f"Citizen consented to share case {case.case_code} with coordinators"
            + (" (including location)" if location_shared else "")
        ),
        created_by="citizen",
    )

    return ShareCaseOut(
        id=case.id,
        case_code=case.case_code,
        is_shared=case.is_shared,
        location_shared=location_shared,
        message="Case shared with relief coordinators.",
    )


@router.get("/{case_id}/timeline", response_model=List[TimelineEventOut])
def get_case_timeline(case_id: int, db: Session = Depends(get_db)) -> List[TimelineEventOut]:
    """Return all recorded audit events for `case_id` ordered oldest to newest."""
    case = db.get(EmergencyCase, case_id)
    if case is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Emergency case {case_id} not found",
        )

    events = (
        db.query(TimelineEvent)
        .filter(TimelineEvent.case_id == case_id)
        .order_by(TimelineEvent.created_at.asc(), TimelineEvent.id.asc())
        .all()
    )
    return [TimelineEventOut.model_validate(event) for event in events]
