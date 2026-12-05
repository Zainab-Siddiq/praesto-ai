"""
Assignment workflow entry point (M2).

`invoke_assignment_workflow` is what `services/ai.py::suggest_assignments` calls. It
runs the Resource and Volunteer agents against read-only inventory/volunteer snapshots
supplied by M1 and returns pending suggestions only. It never writes to the database
and never approves or allocates anything.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from app.workflows import pipeline


def invoke_assignment_workflow(
    case: Any,
    available_resources: Optional[List[Dict[str, Any]]] = None,
    available_volunteers: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """Return `{"case_id": ..., "suggestions": [...]}` for coordinator review."""
    return pipeline.plan_assignments(
        case,
        available_resources=available_resources or [],
        available_volunteers=available_volunteers or [],
    )
