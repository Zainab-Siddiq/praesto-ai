"""
Pydantic schemas for the Volunteer portal endpoints (`/api/volunteer/*`).

Volunteers see and act ONLY on assignments a coordinator has already approved for
them. Case detail is privacy-filtered: location (address/coordinates) is surfaced
only when the citizen explicitly consented to share it (`shared_by_user=True`).
"""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.enums import AssignmentStatus, PriorityLevel


class VolunteerProfileOut(BaseModel):
    """A volunteer's operational relief profile (the `volunteers` row behind their account)."""

    id: int
    user_id: Optional[int] = None
    name: str
    phone: Optional[str] = None
    skills: List[str] = Field(default_factory=list)
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    availability: bool
    status: str

    model_config = ConfigDict(from_attributes=True)


class VolunteerProfileUpdateIn(BaseModel):
    """Partial update of the authenticated volunteer's own profile. All fields optional."""

    name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    phone: Optional[str] = Field(default=None, max_length=40)
    skills: Optional[List[str]] = None
    latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    longitude: Optional[float] = Field(default=None, ge=-180, le=180)
    availability: Optional[bool] = None


class VolunteerActionIn(BaseModel):
    """Optional note a volunteer may attach when accepting/declining/progressing."""

    note: Optional[str] = Field(default=None, max_length=500)


class VolunteerProgressIn(VolunteerActionIn):
    """Body for a mid-response progress update (en route / on scene)."""

    stage: str = Field(..., description="One of: en_route, on_scene")


class VolunteerResourceOut(BaseModel):
    """Minimal resource info attached to an assignment."""

    id: int
    name: str
    category: str
    location: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class VolunteerCaseOut(BaseModel):
    """Privacy-filtered case summary a responding volunteer is allowed to see."""

    id: int
    case_code: str
    category: Optional[str] = None
    description: str
    priority: PriorityLevel
    status: str
    people_affected: Optional[int] = None
    created_at: datetime

    # Surfaced ONLY when the citizen consented to share location.
    location_shared: bool = False
    address: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None


class ProgressStepOut(BaseModel):
    """A single reported step in an assignment's progress history."""

    stage: str
    note: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class VolunteerAssignmentOut(BaseModel):
    """An approved/completed assignment as presented to the responding volunteer."""

    id: int
    case_id: int
    status: AssignmentStatus
    quantity: int
    created_at: datetime
    resource: Optional[VolunteerResourceOut] = None
    current_stage: Optional[str] = None
    progress: List[ProgressStepOut] = Field(default_factory=list)
    case: VolunteerCaseOut


class VolunteerActionOut(BaseModel):
    """Response after a volunteer acts on an assignment."""

    assignment: VolunteerAssignmentOut
    message: str
