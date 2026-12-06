"""
Volunteer Portal Endpoints (`/api/volunteer/*`).

Scope & safety:
- Every endpoint is enforced to the `volunteer` role server-side via `require_role`.
- A volunteer `User` account is lazily linked to one `Volunteer` relief profile the
  first time they open their portal (no manual setup needed after approval).
- Volunteers see and act ONLY on assignments a coordinator has ALREADY APPROVED for
  them. They never approve assignments, never change inventory, and never see cases a
  citizen has not consented to share location for (location is privacy-filtered).
- Each volunteer action appends to an immutable `assignment_progress` log AND writes a
  case `TimelineEvent`, so coordinators keep a full audit trail.

Endpoints:
- GET   /api/volunteer/me                           Get (or lazily create) my profile.
- PATCH /api/volunteer/me                           Update my skills/phone/location/availability.
- GET   /api/volunteer/assignments                  List assignments approved for me.
- GET   /api/volunteer/assignments/{id}             One of my assignments (full detail).
- POST  /api/volunteer/assignments/{id}/accept      Acknowledge and accept the task.
- POST  /api/volunteer/assignments/{id}/decline     Decline the task (frees me; coordinator reassigns).
- POST  /api/volunteer/assignments/{id}/progress    Report en route / on scene.
- POST  /api/volunteer/assignments/{id}/complete    Mark the task completed (frees me).
"""

from typing import List, Optional, Tuple

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.database.session import get_db
from app.models.assignment_progress import AssignmentProgress
from app.models.emergency import EmergencyCase
from app.models.relief import Assignment, Volunteer
from app.models.user import User
from app.models.volunteer_link import VolunteerLink
from app.schemas.enums import VolunteerStage
from app.schemas.volunteer import (
    ProgressStepOut,
    VolunteerActionIn,
    VolunteerActionOut,
    VolunteerAssignmentOut,
    VolunteerCaseOut,
    VolunteerProfileOut,
    VolunteerProfileUpdateIn,
    VolunteerProgressIn,
    VolunteerResourceOut,
)
from app.services.auth import require_role
from app.services.timeline import write_event

router = APIRouter(prefix="/api/volunteer", tags=["Volunteer"])

# Assignment states a volunteer is allowed to see in their portal.
VISIBLE_ASSIGNMENT_STATES = ("approved", "completed")


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def _get_or_create_volunteer(db: Session, user: User) -> Volunteer:
    """
    Return the `Volunteer` profile linked to this user, creating and linking one on
    first access. Keeps the users/volunteers split intact without an ALTER migration.
    """
    link = db.query(VolunteerLink).filter(VolunteerLink.user_id == user.id).first()
    if link is not None:
        volunteer = db.get(Volunteer, link.volunteer_id)
        if volunteer is not None:
            return volunteer
        # Link points at a volunteer row that no longer exists; rebuild below.

    volunteer = Volunteer(
        name=user.name or "Volunteer",
        phone=user.phone,
        skills=[],
        availability=True,
        status="available",
    )
    db.add(volunteer)
    db.flush()  # obtain volunteer.id

    if link is not None:
        link.volunteer_id = volunteer.id
    else:
        db.add(VolunteerLink(user_id=user.id, volunteer_id=volunteer.id))

    db.commit()
    db.refresh(volunteer)
    return volunteer


def _profile_out(db: Session, volunteer: Volunteer) -> VolunteerProfileOut:
    link = db.query(VolunteerLink).filter(VolunteerLink.volunteer_id == volunteer.id).first()
    data = VolunteerProfileOut.model_validate(volunteer)
    data.user_id = link.user_id if link else None
    return data


def _case_out(case) -> VolunteerCaseOut:
    """Build a privacy-filtered case summary (location only if the citizen shared it)."""
    address: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    location_shared = False

    for loc in getattr(case, "locations", []) or []:
        if loc is not None and loc.shared_by_user:
            location_shared = True
            address = loc.address
            latitude = loc.latitude
            longitude = loc.longitude
            break

    return VolunteerCaseOut(
        id=case.id,
        case_code=case.case_code,
        category=case.category,
        description=case.description,
        priority=case.priority,
        status=case.status,
        people_affected=case.people_affected,
        created_at=case.created_at,
        location_shared=location_shared,
        address=address,
        latitude=latitude,
        longitude=longitude,
    )


def _progress_steps(db: Session, assignment_id: int) -> List[AssignmentProgress]:
    return (
        db.query(AssignmentProgress)
        .filter(AssignmentProgress.assignment_id == assignment_id)
        .order_by(AssignmentProgress.created_at.asc(), AssignmentProgress.id.asc())
        .all()
    )


def _assignment_out(db: Session, assignment: Assignment) -> VolunteerAssignmentOut:
    steps = _progress_steps(db, assignment.id)
    return VolunteerAssignmentOut(
        id=assignment.id,
        case_id=assignment.case_id,
        status=assignment.status,
        quantity=assignment.quantity,
        created_at=assignment.created_at,
        resource=(
            VolunteerResourceOut.model_validate(assignment.resource)
            if assignment.resource is not None
            else None
        ),
        current_stage=steps[-1].stage if steps else None,
        progress=[ProgressStepOut.model_validate(s) for s in steps],
        case=_case_out(assignment.case),
    )


def _load_my_assignment(
    db: Session, user: User, assignment_id: int
) -> Tuple[Assignment, Volunteer]:
    """Load an assignment and verify it is approved/assigned to THIS volunteer."""
    volunteer = _get_or_create_volunteer(db, user)
    assignment = (
        db.query(Assignment)
        .options(
            joinedload(Assignment.resource),
            joinedload(Assignment.case).joinedload(EmergencyCase.locations),
        )
        .filter(Assignment.id == assignment_id)
        .first()
    )
    if assignment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Assignment {assignment_id} not found",
        )
    if assignment.volunteer_id != volunteer.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This assignment is not assigned to you.",
        )
    return assignment, volunteer


def _record_step(
    db: Session,
    assignment: Assignment,
    volunteer: Volunteer,
    stage: VolunteerStage,
    note: Optional[str],
) -> None:
    db.add(
        AssignmentProgress(
            assignment_id=assignment.id,
            volunteer_id=volunteer.id,
            stage=stage.value,
            note=(note.strip() if note and note.strip() else None),
        )
    )


def _free_volunteer(volunteer: Volunteer) -> None:
    """Return a volunteer to the available pool (after decline/complete)."""
    volunteer.availability = True
    volunteer.status = "available"


def _require_active(assignment: Assignment) -> None:
    """A volunteer can only act on an assignment that is still approved (not completed)."""
    if assignment.status == "completed":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This assignment is already completed.",
        )
    if assignment.status != "approved":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "You can only respond to an assignment a coordinator has approved "
                f"(current status: '{assignment.status}')."
            ),
        )


# --------------------------------------------------------------------------- #
# Profile
# --------------------------------------------------------------------------- #
@router.get("/me", response_model=VolunteerProfileOut)
def get_my_profile(
    current_user: User = Depends(require_role("volunteer")),
    db: Session = Depends(get_db),
) -> VolunteerProfileOut:
    """Return (lazily creating on first access) the authenticated volunteer's profile."""
    volunteer = _get_or_create_volunteer(db, current_user)
    return _profile_out(db, volunteer)


@router.patch("/me", response_model=VolunteerProfileOut)
def update_my_profile(
    payload: VolunteerProfileUpdateIn,
    current_user: User = Depends(require_role("volunteer")),
    db: Session = Depends(get_db),
) -> VolunteerProfileOut:
    """Update the authenticated volunteer's own skills, phone, location, or availability."""
    volunteer = _get_or_create_volunteer(db, current_user)
    data = payload.model_dump(exclude_unset=True)

    if "name" in data and data["name"]:
        volunteer.name = data["name"].strip()
    if "phone" in data:
        volunteer.phone = (data["phone"] or "").strip() or None
    if "skills" in data and data["skills"] is not None:
        volunteer.skills = [str(s).strip() for s in data["skills"] if str(s).strip()]
    if "latitude" in data:
        volunteer.latitude = data["latitude"]
    if "longitude" in data:
        volunteer.longitude = data["longitude"]
    if "availability" in data and data["availability"] is not None:
        volunteer.availability = bool(data["availability"])
        # Keep the coarse status in step, but never override an active assignment.
        if volunteer.status != "assigned":
            volunteer.status = "available" if volunteer.availability else "unavailable"

    db.commit()
    db.refresh(volunteer)
    return _profile_out(db, volunteer)


# --------------------------------------------------------------------------- #
# Assignments
# --------------------------------------------------------------------------- #
@router.get("/assignments", response_model=List[VolunteerAssignmentOut])
def list_my_assignments(
    current_user: User = Depends(require_role("volunteer")),
    db: Session = Depends(get_db),
) -> List[VolunteerAssignmentOut]:
    """List assignments a coordinator has approved for the authenticated volunteer."""
    volunteer = _get_or_create_volunteer(db, current_user)
    assignments = (
        db.query(Assignment)
        .options(
            joinedload(Assignment.resource),
            joinedload(Assignment.case).joinedload(EmergencyCase.locations),
        )
        .filter(
            Assignment.volunteer_id == volunteer.id,
            Assignment.status.in_(VISIBLE_ASSIGNMENT_STATES),
        )
        .order_by(Assignment.created_at.desc(), Assignment.id.desc())
        .all()
    )
    return [_assignment_out(db, a) for a in assignments]


@router.get("/assignments/{assignment_id}", response_model=VolunteerAssignmentOut)
def get_my_assignment(
    assignment_id: int,
    current_user: User = Depends(require_role("volunteer")),
    db: Session = Depends(get_db),
) -> VolunteerAssignmentOut:
    """Return one of the authenticated volunteer's assignments with its full progress log."""
    assignment, _ = _load_my_assignment(db, current_user, assignment_id)
    if assignment.status not in VISIBLE_ASSIGNMENT_STATES:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="This assignment is not available in your portal yet.",
        )
    return _assignment_out(db, assignment)


@router.post("/assignments/{assignment_id}/accept", response_model=VolunteerActionOut)
def accept_assignment(
    assignment_id: int,
    payload: Optional[VolunteerActionIn] = None,
    current_user: User = Depends(require_role("volunteer")),
    db: Session = Depends(get_db),
) -> VolunteerActionOut:
    """Acknowledge and accept an approved assignment."""
    assignment, volunteer = _load_my_assignment(db, current_user, assignment_id)
    _require_active(assignment)

    note = payload.note if payload else None
    _record_step(db, assignment, volunteer, VolunteerStage.ACCEPTED, note)
    db.commit()
    write_event(
        db=db,
        case_id=assignment.case_id,
        event_type="volunteer_accepted",
        description=f"Volunteer '{volunteer.name}' accepted assignment #{assignment.id}",
        created_by=f"volunteer:{current_user.id}",
    )
    db.refresh(assignment)
    return VolunteerActionOut(
        assignment=_assignment_out(db, assignment),
        message="Assignment accepted. Thank you for responding.",
    )


@router.post("/assignments/{assignment_id}/decline", response_model=VolunteerActionOut)
def decline_assignment(
    assignment_id: int,
    payload: Optional[VolunteerActionIn] = None,
    current_user: User = Depends(require_role("volunteer")),
    db: Session = Depends(get_db),
) -> VolunteerActionOut:
    """
    Decline an approved assignment. The volunteer is freed back to the available pool;
    the assignment stays approved so a coordinator can reassign it.
    """
    assignment, volunteer = _load_my_assignment(db, current_user, assignment_id)
    _require_active(assignment)

    note = payload.note if payload else None
    _record_step(db, assignment, volunteer, VolunteerStage.DECLINED, note)
    _free_volunteer(volunteer)
    db.commit()
    write_event(
        db=db,
        case_id=assignment.case_id,
        event_type="volunteer_declined",
        description=f"Volunteer '{volunteer.name}' declined assignment #{assignment.id}",
        created_by=f"volunteer:{current_user.id}",
    )
    db.refresh(assignment)
    return VolunteerActionOut(
        assignment=_assignment_out(db, assignment),
        message="Assignment declined. A coordinator can now reassign it.",
    )


@router.post("/assignments/{assignment_id}/progress", response_model=VolunteerActionOut)
def report_progress(
    assignment_id: int,
    payload: VolunteerProgressIn,
    current_user: User = Depends(require_role("volunteer")),
    db: Session = Depends(get_db),
) -> VolunteerActionOut:
    """Report a mid-response step: en route to, or arrived on, the scene."""
    allowed = {VolunteerStage.EN_ROUTE.value, VolunteerStage.ON_SCENE.value}
    if payload.stage not in allowed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Progress stage must be one of: {', '.join(sorted(allowed))}.",
        )

    assignment, volunteer = _load_my_assignment(db, current_user, assignment_id)
    _require_active(assignment)

    stage = VolunteerStage(payload.stage)
    _record_step(db, assignment, volunteer, stage, payload.note)
    db.commit()
    write_event(
        db=db,
        case_id=assignment.case_id,
        event_type="volunteer_progress",
        description=(
            f"Volunteer '{volunteer.name}' reported '{stage.value.replace('_', ' ')}' "
            f"on assignment #{assignment.id}"
        ),
        created_by=f"volunteer:{current_user.id}",
    )
    db.refresh(assignment)
    return VolunteerActionOut(
        assignment=_assignment_out(db, assignment),
        message=f"Progress updated: {stage.value.replace('_', ' ')}.",
    )


@router.post("/assignments/{assignment_id}/complete", response_model=VolunteerActionOut)
def complete_assignment(
    assignment_id: int,
    payload: Optional[VolunteerActionIn] = None,
    current_user: User = Depends(require_role("volunteer")),
    db: Session = Depends(get_db),
) -> VolunteerActionOut:
    """
    Mark an approved assignment completed. Sets the assignment to 'completed' and frees
    the volunteer back to the available pool. Inventory already decremented at approval
    time is intentionally not restored.
    """
    assignment, volunteer = _load_my_assignment(db, current_user, assignment_id)
    _require_active(assignment)

    note = payload.note if payload else None
    assignment.status = "completed"
    _record_step(db, assignment, volunteer, VolunteerStage.COMPLETED, note)
    _free_volunteer(volunteer)
    db.commit()
    write_event(
        db=db,
        case_id=assignment.case_id,
        event_type="assignment_completed",
        description=f"Volunteer '{volunteer.name}' completed assignment #{assignment.id}",
        created_by=f"volunteer:{current_user.id}",
    )
    db.refresh(assignment)
    return VolunteerActionOut(
        assignment=_assignment_out(db, assignment),
        message="Assignment marked complete. Thank you for your service.",
    )
