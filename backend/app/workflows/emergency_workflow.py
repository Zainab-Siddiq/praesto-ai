"""
Emergency workflow entry point (M2).

`invoke_emergency_workflow` is what `services/ai.py::run_emergency_workflow` calls.
It prefers the LangGraph orchestration and falls back to the identical deterministic
sequential pipeline if LangGraph is unavailable or errors at the orchestration layer.
Both paths call the same agent functions, so the result is the same.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, Optional

from app.workflows import pipeline

logger = logging.getLogger("rescueflow.ai.workflow")


def invoke_emergency_workflow(
    message: str,
    context: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Return an `AnalyzeResponse`-shaped dict for a citizen emergency message."""
    try:
        from app.workflows.graph import run_emergency_graph

        return run_emergency_graph(message, context)
    except Exception as exc:  # langgraph missing, version mismatch, or node error
        logger.info("LangGraph path unavailable (%s); using sequential pipeline.", exc)
        return pipeline.analyze_emergency(message, context)
