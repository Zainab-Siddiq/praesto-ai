"""
MVP Authentication Router (Phase 3 - Step 9).

Issues signed HMAC bearer tokens for seeded/existing users so
coordinator-only endpoints can be tested and consumed by M4.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.user import User
from app.schemas.auth import AuthTokenRequest, AuthTokenResponse, UserOut
from app.services.auth import create_access_token

router = APIRouter(prefix="/api/auth", tags=["Auth (MVP)"])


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
