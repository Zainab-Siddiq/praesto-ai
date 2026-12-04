"""
AI Workflow Integration Seam (Phase 4 - Step 12).

M1 owns this interface boundary; M2 plugs the real LangGraph workflow inside
these two functions without changing any FastAPI endpoint or database schema.

Rules enforced by this seam:
1. Return dicts strictly matching the frozen Pydantic contracts (`AnalyzeResponse`
   and assignment suggestion items).
2. NEVER write to PostgreSQL directly from AI code — return validated data so
   M1 endpoints persist it deterministically.
3. NEVER mutate resource inventory or auto-approve assignments.
4. On AI failure, raise `AIWorkflowError` so the API returns a controlled error
   instead of fabricating data.
"""

from typing import Any, Dict, List, Optional


class AIWorkflowError(RuntimeError):
    """Controlled exception raised when M2's AI workflow fails or is unavailable."""


def _extract_case_attr(case: Any, field: str, default: Any = None) -> Any:
    """Safely read an attribute from either an ORM `EmergencyCase` or a dict."""
    if isinstance(case, dict):
        return case.get(field, default)
    return getattr(case, field, default)


def run_emergency_workflow(message: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    M2 integration point for citizen emergency message analysis.

    Args:
        message: Raw emergency text reported by the citizen.
        context: Optional context dict (e.g. `{"location": ..., "case_id": ...}`).

    Returns:
        Dict matching `app.schemas.emergency.AnalyzeResponse`:
        {
            "category": str | None,
            "priority": "P1" | "P2" | "P3" | "P4" | "Unknown",
            "facts": dict,
            "risk_indicators": list[str],
            "missing_information": list[str],
            "immediate_action_required": bool,
        }
    """
    # TODO (M2): Replace mock internals below with M2's LangGraph workflow, e.g.:
    #   from app.workflows.emergency_workflow import invoke_emergency_workflow
    #   return invoke_emergency_workflow(message=message, context=context or {})
    ctx = context or {}
    location = ctx.get("location")
    has_location = bool(
        isinstance(location, dict)
        and (
            location.get("latitude") is not None
            or location.get("longitude") is not None
            or location.get("address")
        )
    )

    missing_information: List[str] = []
    if not has_location:
        missing_information.append("location")

    text = message.lower()

    # Valid mock for critical fire / trapped scenarios (matches API.md & golden test)
    if "fire" in text or "trapped" in text:
        facts: Dict[str, Any] = {}
        if "two" in text or "2" in text:
            facts["people_affected"] = 2
        if "trapped" in text:
            facts["people_trapped"] = True

        risk_indicators = ["active_fire"]
        if "trapped" in text:
            risk_indicators.append("people_trapped")

        return {
            "category": "fire",
            "priority": "P1",
            "facts": facts,
            "risk_indicators": risk_indicators,
            "missing_information": missing_information,
            "immediate_action_required": True,
        }

    # Unknown facts stay missing/null — never guessed or fabricated
    return {
        "category": None,
        "priority": "Unknown",
        "facts": {},
        "risk_indicators": [],
        "missing_information": missing_information + ["emergency_category", "severity_details"],
        "immediate_action_required": False,
    }


def suggest_assignments(
    case: Any,
    available_resources: Optional[List[Dict[str, Any]]] = None,
    available_volunteers: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """
    M2 integration point for recommending pending resource & volunteer assignments.

    Note:
    - Accepts `case` (ORM `EmergencyCase` or dict) as the first argument to match
      the M1/M2 contract `suggest_assignments(case) -> dict`.
    - Read-only snapshots of `available_resources` and `available_volunteers` are
      passed in by the endpoint so M2 never queries PostgreSQL directly.
    - Returned suggestions are ONLY recommendations; M1 stores them as `pending`
      and requires human coordinator approval before inventory changes.

    Returns:
        {
            "case_id": int,
            "suggestions": [
                {
                    "resource_id": int | None,
                    "volunteer_id": int | None,
                    "quantity": int,
                    "reason": str,
                }
            ],
        }
    """
    # TODO (M2): Replace mock internals below with M2's LangGraph suggestion workflow, e.g.:
    #   from app.workflows.assignment_workflow import invoke_assignment_workflow
    #   return invoke_assignment_workflow(
    #       case=case,
    #       available_resources=available_resources or [],
    #       available_volunteers=available_volunteers or [],
    #   )
    case_id = _extract_case_attr(case, "id")
    people_affected = _extract_case_attr(case, "people_affected")
    category = (_extract_case_attr(case, "category") or "").lower()

    resources = available_resources or []
    volunteers = available_volunteers or []

    # Pick a matching-category resource with stock > 0, or fall back to first stocked resource
    chosen_resource: Optional[Dict[str, Any]] = None
    for res in resources:
        if res.get("available_quantity", 0) > 0 and category and res.get("category", "").lower() == category:
            chosen_resource = res
            break
    if chosen_resource is None:
        for res in resources:
            if res.get("available_quantity", 0) > 0:
                chosen_resource = res
                break

    # Pick first available volunteer
    chosen_volunteer: Optional[Dict[str, Any]] = None
    for vol in volunteers:
        if vol.get("availability") and vol.get("status") == "available":
            chosen_volunteer = vol
            break

    if chosen_resource is None and chosen_volunteer is None:
        return {"case_id": case_id, "suggestions": []}

    requested_qty = 0
    if chosen_resource is not None:
        target_qty = people_affected if (isinstance(people_affected, int) and people_affected > 0) else 2
        requested_qty = min(target_qty, int(chosen_resource["available_quantity"]))

    return {
        "case_id": case_id,
        "suggestions": [
            {
                "resource_id": chosen_resource["id"] if chosen_resource else None,
                "volunteer_id": chosen_volunteer["id"] if chosen_volunteer else None,
                "quantity": requested_qty,
                "reason": "Mock suggestion based on available stock and volunteer status.",
            }
        ],
    }
