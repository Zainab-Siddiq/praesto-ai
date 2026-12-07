"""
Pydantic schemas for Coordinator, Relief Resources, Assignments, and Facilities endpoints:
- GET   /api/requests
- PATCH /api/requests/{id}/status
- GET   /api/resources
- POST  /api/assignments/suggest
- POST  /api/assignments/{id}/approve
- GET   /api/facilities/nearby
"""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.emergency import LocationOut
from app.schemas.enums import AssignmentStatus, CaseStatus, PriorityLevel


class RequestListItemOut(BaseModel):
    """Summary of a shared emergency case shown in the coordinator requests list."""

    id: int
    case_code: str
    category: Optional[str] = None
    description: str
    priority: PriorityLevel
    status: CaseStatus
    people_affected: Optional[int] = None
    is_shared: bool
    created_at: datetime
    updated_at: datetime
    locations: List[LocationOut] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


class UpdateCaseStatusIn(BaseModel):
    """Request body for PATCH /api/requests/{id}/status."""

    status: CaseStatus


class ResourceOut(BaseModel):
    """Relief resource inventory item."""

    id: int
    name: str
    category: str
    quantity: int
    available_quantity: int
    location: Optional[str] = None
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class VolunteerOut(BaseModel):
    """Relief volunteer record."""

    id: int
    name: str
    phone: Optional[str] = None
    skills: List[str] = Field(default_factory=list)
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    availability: bool
    status: str

    model_config = ConfigDict(from_attributes=True)


class AssignmentSuggestIn(BaseModel):
    """Request body for POST /api/assignments/suggest."""

    case_id: int = Field(..., gt=0)


class AssignmentOut(BaseModel):
    """Detailed assignment record (pending or approved)."""

    id: int
    case_id: int
    volunteer_id: Optional[int] = None
    resource_id: Optional[int] = None
    quantity: int
    status: AssignmentStatus
    approved_by: Optional[int] = None
    created_at: datetime
    resource: Optional[ResourceOut] = None
    volunteer: Optional[VolunteerOut] = None

    model_config = ConfigDict(from_attributes=True)


class AssignmentSuggestOut(BaseModel):
    """Response contract for POST /api/assignments/suggest."""

    case_id: int
    suggestions: List[AssignmentOut]
    note: str = (
        "Suggestions are created in 'pending' status. "
        "A human coordinator must approve before stock or volunteer availability changes."
    )


class AssignmentApproveOut(BaseModel):
    """Response contract for POST /api/assignments/{id}/approve."""

    assignment: AssignmentOut
    remaining_available_quantity: Optional[int] = None
    message: str


class FacilityOut(BaseModel):
    """Static verified reference facility from seed data (no live capacity claims)."""

    id: str
    name: str
    type: str
    address: str
    latitude: float
    longitude: float
    phone: Optional[str] = None
    verified: bool = True
    distance_km: Optional[float] = None
    disclaimer: str = (
        "Reference directory entry only; does not indicate live bed, staff, or ambulance availability."
    )
