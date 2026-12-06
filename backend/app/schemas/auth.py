"""Pydantic schemas for MVP authentication and user identity responses."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.enums import RoleRequestStatus, UserRole


class UserOut(BaseModel):
    """Public-safe representation of a platform user."""

    id: int
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    role: UserRole
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AuthTokenRequest(BaseModel):
    """
    Minimal MVP login request (demo/hackathon auth, no plain-text passwords).
    Provide `email` of an existing seeded/registered user to receive a signed bearer token.
    """

    email: str


class AuthTokenResponse(BaseModel):
    """Signed bearer token response returned by `/api/auth/token`."""

    access_token: str
    token_type: str = "bearer"
    user: UserOut


class RegisterRequest(BaseModel):
    """
    Public self-registration request.

    Everyone is created as a `citizen`. Asking for `coordinator` or `volunteer`
    only opens a pending role request that a coordinator must approve.
    """

    name: str = Field(..., min_length=1, max_length=120)
    email: str = Field(..., min_length=3, max_length=254)
    phone: Optional[str] = Field(default=None, max_length=40)
    requested_role: UserRole = UserRole.CITIZEN

    @field_validator("name")
    @classmethod
    def _name_not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("name must not be blank")
        return v.strip()

    @field_validator("email")
    @classmethod
    def _email_basic_shape(cls, v: str) -> str:
        v = v.strip()
        if "@" not in v or "." not in v.split("@")[-1]:
            raise ValueError("email must be a valid email address")
        return v


class RoleRequestOut(BaseModel):
    """A role-elevation request record."""

    id: int
    user_id: int
    requested_role: UserRole
    status: RoleRequestStatus
    reviewed_by: Optional[int] = None
    created_at: datetime
    reviewed_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class RegisterResponse(BaseModel):
    """Response returned by `/api/auth/register` (also logs the new citizen in)."""

    access_token: str
    token_type: str = "bearer"
    user: UserOut
    role_request: Optional[RoleRequestOut] = None
    message: str


class RoleDecisionOut(BaseModel):
    """Response returned when a coordinator approves/rejects a role request."""

    role_request: RoleRequestOut
    user: UserOut
    message: str
