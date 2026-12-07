"""
Core AI pipeline (M2) — the single source of truth for emergency analysis and
assignment planning. Both the LangGraph nodes and the deterministic fallback call
these functions, so results are identical regardless of orchestration path.

Nothing here touches the database. Inventory/volunteer data arrives as read-only
snapshots supplied by M1's endpoints.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from app.agents.emergency_agent import UnderstandingAgent
from app.agents.handoff_agent import HandoffAgent
from app.agents.priority_agent import PriorityAgent
from app.agents.resource_agent import ResourceAgent
from app.agents.volunteer_agent import VolunteerAgent
from app.rules.safety_rules import evaluate_safety
from app.schemas.ai_schemas import (
    EmergencyUnderstanding,
    PriorityAssessment,
    SafetyAssessment,
)
from app.schemas.enums import PriorityLevel


# --------------------------------------------------------------------------- #
# Emergency understanding steps (shared by graph nodes and fallback)
# --------------------------------------------------------------------------- #
def understand(message: str) -> EmergencyUnderstanding:
    """Step 1: extract validated facts from the raw message."""
    return UnderstandingAgent().run(message)


def assess(understanding: EmergencyUnderstanding) -> Tuple[SafetyAssessment, PriorityAssessment]:
    """Steps 2-3: deterministic safety flags, then an explainable priority."""
    safety = evaluate_safety(understanding)
    priority = PriorityAgent().run(understanding, safety)
    return safety, priority


def _has_location(context: Optional[Dict[str, Any]]) -> bool:
    """Match M1's contract: a location counts only if lat/lng/address is present."""
    ctx = context or {}
    location = ctx.get("location")
    return bool(
        isinstance(location, dict)
        and (
            location.get("latitude") is not None
            or location.get("longitude") is not None
            or location.get("address")
        )
    )


def build_analyze_result(
    understanding: EmergencyUnderstanding,
    safety: SafetyAssessment,
    priority: PriorityAssessment,
    context: Optional[Dict[str, Any]],
) -> Dict[str, Any]:
    """Assemble the dict matching `app.schemas.emergency.AnalyzeResponse`."""
    missing_information: List[str] = []
    if not _has_location(context):
        missing_information.append("location")
    for item in understanding.missing_information:
        if item not in missing_information:
            missing_information.append(item)

    immediate = (
        priority.priority == PriorityLevel.P1 or safety.immediate_guidance_required
    )

    return {
        "category": understanding.category,
        "priority": priority.priority.value,
        "facts": understanding.to_facts(),
        "risk_indicators": list(understanding.risk_indicators),
        "missing_information": missing_information,
        "immediate_action_required": bool(immediate),
    }


def analyze_emergency(message: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Deterministic sequential emergency analysis (fallback + reference path)."""
    understanding = understand(message)
    safety, priority = assess(understanding)
    return build_analyze_result(understanding, safety, priority, context)


# --------------------------------------------------------------------------- #
# Assignment planning (Resource + Volunteer agents)
# --------------------------------------------------------------------------- #
def _case_attr(case: Any, field: str, default: Any = None) -> Any:
    if isinstance(case, dict):
        return case.get(field, default)
    return getattr(case, field, default)


def plan_assignments(
    case: Any,
    available_resources: Optional[List[Dict[str, Any]]] = None,
    available_volunteers: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """
    Produce pending assignment suggestions for a shared case.

    Returns a dict matching the `services.ai.suggest_assignments` contract:
        {"case_id": int|None, "suggestions": [{resource_id, volunteer_id, quantity, reason}]}

    The first suggestion always pairs the best-matching stocked resource with the
    best-matching available volunteer, which the M1 endpoint then stores as `pending`.
    """
    case_id = _case_attr(case, "id")
    category = _case_attr(case, "category")
    people_affected = _case_attr(case, "people_affected")

    resources = available_resources or []
    volunteers = available_volunteers or []

    resource_rec = ResourceAgent().run(category, people_affected, resources)
    volunteer_rec = VolunteerAgent().run(category, volunteers)

    top_req = next(
        (r for r in resource_rec.requirements if r.resource_id is not None and r.available > 0),
        None,
    )
    top_vol = volunteer_rec.recommended[0] if volunteer_rec.recommended else None

    suggestions: List[Dict[str, Any]] = []
    if top_req is not None or top_vol is not None:
        quantity = 0
        if top_req is not None:
            quantity = min(top_req.required, top_req.available)
            if quantity <= 0:
                quantity = min(1, top_req.available)

        reason_parts: List[str] = []
        if top_req is not None:
            reason_parts.append(
                f"{top_req.resource} (need {top_req.required}, available {top_req.available})"
            )
        if top_vol is not None:
            reason_parts.append(f"volunteer {top_vol.name or top_vol.volunteer_id}: {top_vol.reason}")
        reason = "; ".join(reason_parts) or "Recommended pending assignment for coordinator review."

        suggestions.append(
            {
                "resource_id": top_req.resource_id if top_req is not None else None,
                "volunteer_id": top_vol.volunteer_id if top_vol is not None else None,
                "quantity": quantity,
                "reason": reason,
            }
        )

    return {"case_id": case_id, "suggestions": suggestions}
