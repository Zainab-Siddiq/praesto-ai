"""
Pydantic schemas for Citizen Emergency endpoints:
- POST /api/emergency/analyze
- POST /api/emergency/create
- GET  /api/emergency/{id}
- POST /api/emergency/{id}/share
- GET  /api/emergency/{id}/timeline
"""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.enums import AssignmentStatus, CaseStatus, PriorityLevel


class LocationIn(BaseModel):
    """Location payload submitted by a citizen (all fields optional; unknown stays null)."""

    latitude: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    longitude: Optional[float] = Field(default=None, ge=-180.0, le=180.0)
    address: Optional[str] = None
    shared_by_user: bool = False


class LocationOut(BaseModel):
    """Location record returned by the API."""

    id: int
    case_id: int
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    address: Optional[str] = None
    shared_by_user: bool

    model_config = ConfigDict(from_attributes=True)


class IncidentDetailIn(BaseModel):
    """Optional structured medical/incident facts; unknown fields stay null."""

    age: Optional[int] = Field(default=None, ge=0, le=130)
    relationship: Optional[str] = None
    conscious: Optional[bool] = None
    breathing: Optional[bool] = None
    bleeding: Optional[bool] = None
    injury: Optional[str] = None
    additional_information: Optional[str] = None


class IncidentDetailOut(BaseModel):
    """Incident details record returned with a full emergency case."""

    id: int
    case_id: int
    age: Optional[int] = None
    relationship: Optional[str] = None
    conscious: Optional[bool] = None
    breathing: Optional[bool] = None
    bleeding: Optional[bool] = None
    injury: Optional[str] = None
    additional_information: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class TimelineEventOut(BaseModel):
    """Single chronological audit event on a case timeline."""

    id: int
    case_id: int
    event_type: str
    description: str
    created_at: datetime
    created_by: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class AssignmentSummaryOut(BaseModel):
    """Compact assignment summary nested inside full case details."""

    id: int
    case_id: int
    volunteer_id: Optional[int] = None
    resource_id: Optional[int] = None
    quantity: int
    status: AssignmentStatus
    approved_by: Optional[int] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AnalyzeRequest(BaseModel):
    """
    Request contract for POST /api/emergency/analyze.
    `location` can be null when unknown; `case_id` is optional for timeline logging.
    """

    message: str = Field(..., min_length=1, description="Raw emergency report from citizen")
    location: Optional[LocationIn] = None
    case_id: Optional[int] = None


class AnalyzeResponse(BaseModel):
    """
    Frozen response contract for POST /api/emergency/analyze.
    Matches the exact structure shared with M2 (AI) and M3 (Citizen FE).
    """

    category: Optional[str] = None
    priority: PriorityLevel
    facts: Dict[str, Any] = Field(default_factory=dict)
    risk_indicators: List[str] = Field(default_factory=list)
    missing_information: List[str] = Field(default_factory=list)
    immediate_action_required: bool


class CreateCaseIn(BaseModel):
    """Request contract for POST /api/emergency/create."""

    category: Optional[str] = None
    description: str = Field(..., min_length=1, description="Emergency description")
    priority: PriorityLevel = PriorityLevel.UNKNOWN
    people_affected: Optional[int] = Field(default=None, ge=0)
    incident_details: Optional[IncidentDetailIn] = None
    location: Optional[LocationIn] = None


class CaseOut(BaseModel):
    """Full emergency case representation returned by create and get-by-id endpoints."""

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
    incident_details: Optional[IncidentDetailOut] = None
    locations: List[LocationOut] = Field(default_factory=list)
    assignments: List[AssignmentSummaryOut] = Field(default_factory=list)
    timeline_events: List[TimelineEventOut] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


class ShareCaseIn(BaseModel):
    """
    Explicit consent payload for POST /api/emergency/{id}/share.
    `consent_given` must be True; `share_location` optionally shares attached location(s).
    """

    consent_given: bool = True
    share_location: bool = False


class ShareCaseOut(BaseModel):
    """Response returned after a citizen consents to share a case with coordinators."""

    id: int
    case_code: str
    is_shared: bool
    location_shared: bool
    message: str
