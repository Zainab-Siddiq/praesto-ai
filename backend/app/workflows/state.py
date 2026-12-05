"""
Shared LangGraph workflow state (M2 Execution Guide - Step 3).

A single typed state object so one node's validated output can safely become the
next node's input. Validated Pydantic objects are stored as plain dicts in state.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, TypedDict


class EmergencyState(TypedDict, total=False):
    """State threaded through the emergency understanding graph."""

    original_message: str
    context: Dict[str, Any]
    understanding: Dict[str, Any]
    safety: Dict[str, Any]
    priority: Dict[str, Any]
    handoff: Dict[str, Any]
    analyze_result: Dict[str, Any]
    route: Optional[str]
    errors: List[str]
