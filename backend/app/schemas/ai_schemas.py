"""
M2 (AI / Agents) internal Pydantic schemas.

These schemas define the validated input/output contracts BETWEEN the M2 agents
(Understanding -> Safety -> Priority -> Resource -> Volunteer -> Handoff). They are
owned by M2 and are intentionally separate from M1's frozen API schemas in
`app.schemas.emergency` / `app.schemas.relief`.

Design principles (M2 Execution Guide):
- Legitimately unknown fields stay `None` / empty, never guessed.
- One agent's validated output can safely become another agent's input.
- Nothing here writes to the database; M1 persists validated results.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from app.schemas.enums import PriorityLevel


class EmergencyUnderstanding(BaseModel):
    """Structured interpretation of a raw citizen emergency message."""

    original_message: str
    category: Optional[str] = None          # medical | fire | flood | accident | natural_disaster | missing_person | None
    incident_type: Optional[str] = None     # free-form sub-type when reported (e.g. "fall")
    description: str = ""
    people_affected: Optional[int] = Field(default=None, ge=0)
    people_trapped: Optional[bool] = None
    injuries: List[str] = Field(default_factory=list)
    consciousness: Optional[str] = None      # "conscious" | "unconscious" | None
    bleeding: Optional[bool] = None
    location_text: Optional[str] = None
    # Normalized machine tokens, e.g. "active_fire", "people_trapped", "severe_bleeding"
    risk_indicators: List[str] = Field(default_factory=list)
    missing_information: List[str] = Field(default_factory=list)

    def to_facts(self) -> Dict[str, Any]:
        """Compact dict of known facts (drops None / empty) for the analyze contract."""
        facts: Dict[str, Any] = {}
        if self.people_affected is not None:
            facts["people_affected"] = self.people_affected
        if self.people_trapped is not None:
            facts["people_trapped"] = self.people_trapped
        if self.incident_type:
            facts["incident_type"] = self.incident_type
        if self.injuries:
            facts["injuries"] = self.injuries
        if self.consciousness:
            facts["consciousness"] = self.consciousness
        if self.bleeding is not None:
            facts["bleeding"] = self.bleeding
        return facts


class SafetyAssessment(BaseModel):
    """Deterministic safety-rule output. High-risk flags cannot be overridden by an LLM."""

    flags: List[str] = Field(default_factory=list)
    immediate_guidance_required: bool = False
    guidance: List[str] = Field(default_factory=list)


class PriorityAssessment(BaseModel):
    """Explainable urgency recommendation."""

    priority: PriorityLevel
    reasons: List[str] = Field(default_factory=list)
    requires_human_review: bool = True


class ResourceRequirement(BaseModel):
    """A single required-vs-available comparison line."""

    resource: str
    category: str
    resource_id: Optional[int] = None
    required: int = Field(ge=0)
    available: int = Field(ge=0)
    shortage: int = Field(ge=0)


class ResourceRecommendation(BaseModel):
    """Resource Agent output: requirements compared against real backend inventory."""

    requirements: List[ResourceRequirement] = Field(default_factory=list)
    inventory_available: bool = True
    requires_approval: bool = True
    note: str = "Recommendation only; a human coordinator must approve before stock changes."


class VolunteerMatch(BaseModel):
    """A single recommended volunteer with an explanation."""

    volunteer_id: int
    name: Optional[str] = None
    matched_skills: List[str] = Field(default_factory=list)
    reason: str = ""


class VolunteerRecommendation(BaseModel):
    """Volunteer Agent output: eligible volunteers from real backend records."""

    recommended: List[VolunteerMatch] = Field(default_factory=list)
    requires_human_approval: bool = True
    note: str = "Recommendation only; a coordinator must approve before any assignment."


class HandoffSummary(BaseModel):
    """Aggregated, factual emergency handoff report for M3 / M4 display."""

    case_summary: str
    category: Optional[str] = None
    priority: PriorityLevel
    people_affected: Optional[int] = None
    risk_indicators: List[str] = Field(default_factory=list)
    required_resources: List[str] = Field(default_factory=list)
    recommended_volunteers: List[int] = Field(default_factory=list)
    missing_information: List[str] = Field(default_factory=list)
    recommended_action: str = "Human coordinator review required."
    requires_human_approval: bool = True
