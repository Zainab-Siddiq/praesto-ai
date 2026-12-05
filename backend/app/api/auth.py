"""
MVP Authentication Router (Phase 3 - Step 9, extended with self-registration).

Endpoints:
- POST /api/auth/token                      Issue a bearer token for an existing user.
- POST /api/auth/register                   Public self-registration (always citizen).
- GET  /api/auth/me                         Return the authenticated user.
- GET  /api/auth/role-requests              Coordinator-only: list role-elevation requests.
- POST /api/auth/role-requests/{id}/approve Coordinator-only: approve + upgrade role.
- POST /api/auth/role-requests/{id}/reject  Coordinator-only: reject a request.

Role model (real-system pattern):
Everyone self-registers as a `citizen`. Requesting `coordinator`/`volunteer` opens a
PENDING request that an existing coordinator must approve before the role is granted.
This prevents self-granted privilege escalation. The seeded coordinator bootstraps
the first approvals.
"""

from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.role_request import RoleRequest
from app.models.user import User
from app.schemas.auth import (
    AuthTokenRequest,
    AuthTokenResponse,
    RegisterRequest,
    RegisterResponse,
    RoleDecisionOut,
    RoleRequestOut,
    UserOut,
)
from app.schemas.enums import RoleRequestStatus, UserRole
from app.services.auth import create_access_token, get_current_user, require_role

router = APIRouter(prefix="/api/auth", tags=["Auth (MVP)"])

# Roles that require coordinator approval (never self-granted).
ELEVATED_ROLES = {UserRole.COORDINATOR, UserRole.VOLUNTEER}


@router.post("/token", response_model=AuthTokenResponse)
def issue_mvp_token(payload: AuthTokenRequest, db: Session = Depends(get_db)) -> AuthTokenResponse:
    """
    Issue a signed MVP bearer token for an existing user identified by email.
    No plain-text passwords are stored or transmitted.
    """
    user = db.query(User).filter(User.email == payload.email).first()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No user found with email '{payload.email}'",
        )

    token = create_access_token(user)
    return AuthTokenResponse(
        access_token=token,
        token_type="bearer",
        user=UserOut.model_validate(user),
    )


@router.post("/register", response_model=RegisterResponse, status_code=status.HTTP_201_CREATED)
def register_user(payload: RegisterRequest, db: Session = Depends(get_db)) -> RegisterResponse:
    """
    Public self-registration. Always creates a `citizen` and returns a bearer token.
    A requested `coordinator`/`volunteer` role is NOT granted here; it opens a pending
    role request for coordinator approval.
    """
    existing = db.query(User).filter(User.email == payload.email).first()
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"An account already exists for '{payload.email}'.",
        )

    user = User(
        name=payload.name,
        email=payload.email,
        phone=payload.phone,
        role=UserRole.CITIZEN.value,  # safe default; elevation requires approval
    )
    db.add(user)
    db.flush()  # obtain user.id

    role_request: Optional[RoleRequest] = None
    if payload.requested_role in ELEVATED_ROLES:
        role_request = RoleRequest(
            user_id=user.id,
            requested_role=payload.requested_role.value,
            status=RoleRequestStatus.PENDING.value,
        )
        db.add(role_request)
        db.flush()

    db.commit()
    db.refresh(user)
    if role_request is not None:
        db.refresh(role_request)

    token = create_access_token(user)
    message = "Registered successfully as citizen."
    if role_request is not None:
        message += (
            f" Your request for the '{payload.requested_role.value}' role is pending "
            "coordinator approval."
        )

    return RegisterResponse(
        access_token=token,
        token_type="bearer",
        user=UserOut.model_validate(user),
        role_request=RoleRequestOut.model_validate(role_request) if role_request else None,
        message=message,
    )


@router.get("/me", response_model=UserOut)
def read_me(current_user: User = Depends(get_current_user)) -> UserOut:
    """Return the currently authenticated user (verifies the bearer token)."""
    return UserOut.model_validate(current_user)


@router.get("/role-requests", response_model=List[RoleRequestOut])
def list_role_requests(
    request_status: Optional[RoleRequestStatus] = Query(default=None, alias="status"),
    _: User = Depends(require_role("coordinator")),
    db: Session = Depends(get_db),
) -> List[RoleRequestOut]:
    """Coordinator-only: list role-elevation requests, optionally filtered by status."""
    query = db.query(RoleRequest)
    if request_status is not None:
        query = query.filter(RoleRequest.status == request_status.value)
    requests = query.order_by(RoleRequest.created_at.asc(), RoleRequest.id.asc()).all()
    return [RoleRequestOut.model_validate(r) for r in requests]


def _load_pending_request(db: Session, request_id: int) -> RoleRequest:
    req = db.get(RoleRequest, request_id)
    if req is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Role request {request_id} not found",
        )
    if req.status != RoleRequestStatus.PENDING.value:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Role request {request_id} has already been {req.status}.",
        )
    return req


@router.post("/role-requests/{request_id}/approve", response_model=RoleDecisionOut)
def approve_role_request(
    request_id: int,
    current_user: User = Depends(require_role("coordinator")),
    db: Session = Depends(get_db),
) -> RoleDecisionOut:
    """
    Coordinator-only: approve a pending request and upgrade the user's role.
    The user must re-authenticate (`/api/auth/token`) to receive a token carrying
    the new role.
    """
    req = _load_pending_request(db, request_id)

    user = db.get(User, req.user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User {req.user_id} for this request no longer exists.",
        )

    user.role = req.requested_role
    req.status = RoleRequestStatus.APPROVED.value
    req.reviewed_by = current_user.id
    req.reviewed_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(req)
    db.refresh(user)

    return RoleDecisionOut(
        role_request=RoleRequestOut.model_validate(req),
        user=UserOut.model_validate(user),
        message=(
            f"Approved. '{user.email}' is now a {user.role}. "
            "They must log in again to get a token with the new role."
        ),
    )


@router.post("/role-requests/{request_id}/reject", response_model=RoleDecisionOut)
def reject_role_request(
    request_id: int,
    current_user: User = Depends(require_role("coordinator")),
    db: Session = Depends(get_db),
) -> RoleDecisionOut:
    """Coordinator-only: reject a pending request. The user's role is unchanged."""
    req = _load_pending_request(db, request_id)

    user = db.get(User, req.user_id)
    req.status = RoleRequestStatus.REJECTED.value
    req.reviewed_by = current_user.id
    req.reviewed_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(req)

    return RoleDecisionOut(
        role_request=RoleRequestOut.model_validate(req),
        user=UserOut.model_validate(user),
        message=f"Rejected the '{req.requested_role}' request for '{user.email}'. Role unchanged.",
    )
