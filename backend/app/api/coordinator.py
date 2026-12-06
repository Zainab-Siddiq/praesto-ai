"""
Coordinator & Relief Operations Endpoints (Phase 2 - Step 7 & Phase 3 - Step 9).

Endpoints:
- GET   /api/requests                 (coordinator-only, shared cases only)
- PATCH /api/requests/{id}/status     (coordinator-only)
- GET   /api/resources
- POST  /api/assignments/suggest      (coordinator-only; creates pending suggestions)
- POST  /api/assignments/{id}/approve (coordinator-only; deterministic stock decrement)
"""

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.database.session import get_db
from app.models.emergency import EmergencyCase
from app.models.relief import Assignment, Resource, Volunteer
from app.models.user import User
from app.schemas.emergency import CaseOut
from app.schemas.enums import CaseStatus, PriorityLevel
from app.schemas.relief import (
    AssignmentApproveOut,
    AssignmentOut,
    AssignmentSuggestIn,
    AssignmentSuggestOut,
    RequestListItemOut,
    ResourceOut,
    UpdateCaseStatusIn,
)
from app.services.ai import AIWorkflowError, suggest_assignments
from app.services.auth import require_role
from app.services.timeline import write_event

router = APIRouter(prefix="/api", tags=["Coordinator & Relief"])


@router.get("/requests", response_model=List[RequestListItemOut])
def list_shared_requests(
    case_status: Optional[CaseStatus] = Query(default=None, alias="status"),
    priority: Optional[PriorityLevel] = Query(default=None),
    _: User = Depends(require_role("coordinator")),
    db: Session = Depends(get_db),
) -> List[RequestListItemOut]:
    """
    List citizen cases that have explicitly consented to sharing (`is_shared=True`).
    Protected server-side to the `coordinator` role.
    """
    query = (
        db.query(EmergencyCase)
        .options(joinedload(EmergencyCase.locations))
        .filter(EmergencyCase.is_shared.is_(True))
    )

    if case_status is not None:
        query = query.filter(EmergencyCase.status == case_status.value)
    if priority is not None:
        query = query.filter(EmergencyCase.priority == priority.value)

    cases = query.order_by(EmergencyCase.created_at.desc()).all()
    return [RequestListItemOut.model_validate(c) for c in cases]


@router.patch("/requests/{case_id}/status", response_model=CaseOut)
def update_request_status(
    case_id: int,
    payload: UpdateCaseStatusIn,
    current_user: User = Depends(require_role("coordinator")),
    db: Session = Depends(get_db),
) -> CaseOut:
    """
    Deterministically update a shared emergency case's status.
    Coordinator-only; records a `status_changed` event on the timeline.
    """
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

    if not case.is_shared:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot modify status of a case that has not been shared by the citizen.",
        )

    previous_status = case.status
    case.status = payload.status.value
    db.commit()
    db.refresh(case)

    write_event(
        db=db,
        case_id=case.id,
        event_type="status_changed",
        description=f"Case status updated from '{previous_status}' to '{case.status}'",
        created_by=f"coordinator:{current_user.id}",
    )

    # Expire cached timeline_events so the newly written event is included in CaseOut
    db.expire(case, ["timeline_events"])
    return CaseOut.model_validate(case)


@router.get("/resources", response_model=List[ResourceOut])
def list_resources(db: Session = Depends(get_db)) -> List[ResourceOut]:
    """Return current relief supply inventory ordered by ID."""
    resources = db.query(Resource).order_by(Resource.id.asc()).all()
    return [ResourceOut.model_validate(r) for r in resources]


@router.post("/assignments/suggest", response_model=AssignmentSuggestOut)
def suggest_case_assignments(
    payload: AssignmentSuggestIn,
    current_user: User = Depends(require_role("coordinator")),
    db: Session = Depends(get_db),
) -> AssignmentSuggestOut:
    """
    Suggest resource and volunteer assignments for a shared emergency case via `services/ai.py`.

    Safety & determinism guarantees:
    - Passes read-only snapshots of available resources & volunteers to `suggest_assignments`
      so AI code never queries or writes PostgreSQL directly.
    - Creates `Assignment` rows ONLY with `status='pending'` (`approved_by=None`).
    - NEVER decrements `resources.available_quantity` or auto-approves.
    - On AI failure or invalid output, returns a controlled 502 error (never fabricates data).
    """
    case = db.get(EmergencyCase, payload.case_id)
    if case is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Emergency case {payload.case_id} not found",
        )

    if not case.is_shared:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Case must be shared by the citizen before suggesting assignments.",
        )

    available_resources = (
        db.query(Resource)
        .filter(Resource.available_quantity > 0)
        .order_by(Resource.id.asc())
        .all()
    )
    available_volunteers = (
        db.query(Volunteer)
        .filter(Volunteer.availability.is_(True), Volunteer.status == "available")
        .order_by(Volunteer.id.asc())
        .all()
    )

    if not available_resources and not available_volunteers:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No available resources or volunteers found to suggest.",
        )

    resource_snapshots = [
        {
            "id": r.id,
            "name": r.name,
            "category": r.category,
            "available_quantity": r.available_quantity,
            "location": r.location,
        }
        for r in available_resources
    ]
    volunteer_snapshots = [
        {
            "id": v.id,
            "name": v.name,
            "skills": v.skills,
            "latitude": v.latitude,
            "longitude": v.longitude,
            "availability": v.availability,
            "status": v.status,
        }
        for v in available_volunteers
    ]

    try:
        ai_output = suggest_assignments(
            case,
            available_resources=resource_snapshots,
            available_volunteers=volunteer_snapshots,
        )
        raw_suggestions = ai_output.get("suggestions")
        if not isinstance(raw_suggestions, list):
            raise ValueError("Invalid suggestions list from AI workflow")
    except AIWorkflowError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="AI assignment workflow returned an invalid or unavailable response.",
        ) from exc

    if not raw_suggestions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No suitable assignment suggestions could be generated for this case.",
        )

    resource_map = {r.id: r for r in available_resources}
    volunteer_map = {v.id: v for v in available_volunteers}

    created_ids: List[int] = []
    for item in raw_suggestions:
        if not isinstance(item, dict):
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="AI assignment workflow returned malformed suggestion item.",
            )

        resource_id = item.get("resource_id")
        volunteer_id = item.get("volunteer_id")
        qty = int(item.get("quantity") or 0)

        if resource_id is None and volunteer_id is None:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="AI suggested an empty assignment without a resource or volunteer.",
            )

        if resource_id is not None and resource_id not in resource_map:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"AI suggested invalid or out-of-stock resource_id={resource_id}.",
            )
        if volunteer_id is not None and volunteer_id not in volunteer_map:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"AI suggested invalid or unavailable volunteer_id={volunteer_id}.",
            )
        if qty < 0:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="AI suggested negative resource quantity.",
            )
        if resource_id is not None and qty > resource_map[resource_id].available_quantity:
            qty = resource_map[resource_id].available_quantity

        pending_assignment = Assignment(
            case_id=case.id,
            volunteer_id=volunteer_id,
            resource_id=resource_id,
            quantity=qty,
            status="pending",
            approved_by=None,
        )
        db.add(pending_assignment)
        db.flush()
        created_ids.append(pending_assignment.id)

    db.commit()

    for aid in created_ids:
        a = db.get(Assignment, aid)
        write_event(
            db=db,
            case_id=case.id,
            event_type="assignment_suggested",
            description=(
                f"Pending assignment #{a.id} suggested "
                f"(resource_id={a.resource_id}, qty={a.quantity}, "
                f"volunteer_id={a.volunteer_id})"
            ),
            created_by=f"coordinator:{current_user.id}",
        )

    loaded_suggestions = (
        db.query(Assignment)
        .options(joinedload(Assignment.resource), joinedload(Assignment.volunteer))
        .filter(Assignment.id.in_(created_ids))
        .order_by(Assignment.id.asc())
        .all()
    )

    return AssignmentSuggestOut(
        case_id=case.id,
        suggestions=[AssignmentOut.model_validate(a) for a in loaded_suggestions],
    )


@router.post("/assignments/{assignment_id}/approve", response_model=AssignmentApproveOut)
def approve_assignment(
    assignment_id: int,
    current_user: User = Depends(require_role("coordinator")),
    db: Session = Depends(get_db),
) -> AssignmentApproveOut:
    """
    Coordinator-only deterministic assignment approval:
    1. Enforce `coordinator` role server-side.
    2. Verify assignment is `pending`.
    3. Reject over-allocation (`quantity > available_quantity` -> 400).
    4. Atomically decrement `resources.available_quantity` and mark volunteer assigned.
    5. Record `approved_by = current_user.id` and log `assignment_approved` timeline event.
    """
    assignment = db.get(Assignment, assignment_id)
    if assignment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Assignment {assignment_id} not found",
        )

    if assignment.status != "pending":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Assignment {assignment_id} cannot be approved (current status: '{assignment.status}').",
        )

    remaining_qty: Optional[int] = None

    if assignment.resource_id is not None:
        res_query = db.query(Resource).filter(Resource.id == assignment.resource_id)
        # Use row-level lock on PostgreSQL (skip on SQLite test dialect)
        if db.bind is not None and db.bind.dialect.name != "sqlite":
            res_query = res_query.with_for_update()
        resource = res_query.first()

        if resource is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Resource {assignment.resource_id} not found",
            )

        if assignment.quantity > resource.available_quantity:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Not enough stock",
            )

        resource.available_quantity -= assignment.quantity
        remaining_qty = resource.available_quantity

    if assignment.volunteer_id is not None:
        volunteer = db.get(Volunteer, assignment.volunteer_id)
        if volunteer is not None:
            volunteer.availability = False
            volunteer.status = "assigned"

    assignment.status = "approved"
    assignment.approved_by = current_user.id
    db.commit()
    db.refresh(assignment)

    write_event(
        db=db,
        case_id=assignment.case_id,
        event_type="assignment_approved",
        description=(
            f"Assignment #{assignment.id} approved by coordinator {current_user.id} "
            f"(resource_id={assignment.resource_id}, qty={assignment.quantity}, "
            f"volunteer_id={assignment.volunteer_id})"
        ),
        created_by=f"coordinator:{current_user.id}",
    )

    loaded = (
        db.query(Assignment)
        .options(joinedload(Assignment.resource), joinedload(Assignment.volunteer))
        .filter(Assignment.id == assignment.id)
        .first()
    )

    return AssignmentApproveOut(
        assignment=AssignmentOut.model_validate(loaded),
        remaining_available_quantity=remaining_qty,
        message="Assignment approved and inventory updated deterministically.",
    )
