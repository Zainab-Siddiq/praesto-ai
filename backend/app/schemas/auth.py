"""Pydantic schemas for MVP authentication and user identity responses."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict

from app.schemas.enums import UserRole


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
