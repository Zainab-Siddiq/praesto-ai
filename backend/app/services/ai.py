"""
AI Workflow Integration Seam (Phase 4 - Step 12).

M1 owns this interface boundary; M2 plugs the real LangGraph workflow inside these
two functions without changing any FastAPI endpoint or database schema.

Rules enforced by this seam:
1. Return dicts strictly matching the frozen Pydantic contracts (`AnalyzeResponse`
   and assignment suggestion items).
2. NEVER write to PostgreSQL directly from AI code — return validated data so
   M1 endpoints persist it deterministically.
3. NEVER mutate resource inventory or auto-approve assignments.
4. On AI failure, raise `AIWorkflowError` so the API returns a controlled error
   instead of fabricating data.

M2 implementation note:
The workflows are deterministic-first and Groq-enhanced. When no Groq key is
configured they run a pure-Python deterministic pipeline, so these functions always
return a valid result offline and never fabricate emergency data. Groq (when
configured) only enriches fields the deterministic pass left empty; deterministic
safety rules can never be overridden by the LLM.
"""

from typing import Any, Dict, List, Optional

from app.workflows.assignment_workflow import invoke_assignment_workflow
from app.workflows.emergency_workflow import invoke_emergency_workflow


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
    try:
        result = invoke_emergency_workflow(message, context or {})
    except AIWorkflowError:
        raise
    except Exception as exc:  # controlled failure, never fabricate data
        raise AIWorkflowError(f"Emergency AI workflow failed: {exc}") from exc

    if not isinstance(result, dict):
        raise AIWorkflowError("Emergency AI workflow returned a non-dict result.")
    return result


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
            "case_id": int | None,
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
    try:
        result = invoke_assignment_workflow(
            case,
            available_resources=available_resources or [],
            available_volunteers=available_volunteers or [],
        )
    except AIWorkflowError:
        raise
    except Exception as exc:  # controlled failure, never fabricate data
        raise AIWorkflowError(f"Assignment AI workflow failed: {exc}") from exc

    if not isinstance(result, dict) or not isinstance(result.get("suggestions"), list):
        raise AIWorkflowError("Assignment AI workflow returned an invalid result.")
    return result
