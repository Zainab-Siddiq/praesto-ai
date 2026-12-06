"""
LangGraph emergency workflow (M2 Execution Guide - Step 11).

Wires the deterministic/LLM agents into one stateful graph with conditional routing:

    understand -> safety -> priority --(route)--> handoff -> END

`langgraph` is imported lazily and the compiled graph is cached. If LangGraph is not
installed or compilation fails, callers fall back to the identical sequential pipeline
(see `emergency_workflow.invoke_emergency_workflow`), so behaviour is unchanged.

Resource and Volunteer agents are NOT part of this graph: the analyze path has no
inventory snapshot. They run in `assignment_workflow`, where M1 supplies read-only
inventory and volunteer records.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from app.agents.handoff_agent import HandoffAgent
from app.agents.priority_agent import PriorityAgent
from app.rules.safety_rules import evaluate_safety
from app.schemas.ai_schemas import (
    EmergencyUnderstanding,
    PriorityAssessment,
    SafetyAssessment,
)
from app.workflows import pipeline
from app.workflows.state import EmergencyState

# Emergency categories that would additionally benefit from relief (resource/volunteer)
# planning downstream. Used only to demonstrate conditional routing here.
_RELIEF_CATEGORIES = {"flood", "natural_disaster", "other", None}

_COMPILED = None  # cached compiled graph


# --------------------------------------------------------------------------- #
# Graph nodes (each returns a partial state update)
# --------------------------------------------------------------------------- #
def _node_understand(state: EmergencyState) -> Dict[str, Any]:
    understanding = pipeline.understand(state["original_message"])
    return {"understanding": understanding.model_dump()}


def _node_safety(state: EmergencyState) -> Dict[str, Any]:
    understanding = EmergencyUnderstanding(**state["understanding"])
    safety = evaluate_safety(understanding)
    return {"safety": safety.model_dump()}


def _node_priority(state: EmergencyState) -> Dict[str, Any]:
    understanding = EmergencyUnderstanding(**state["understanding"])
    safety = SafetyAssessment(**state["safety"])
    priority = PriorityAgent().run(understanding, safety)
    route = "relief" if understanding.category in _RELIEF_CATEGORIES else "direct"
    return {"priority": priority.model_dump(), "route": route}


def _route_after_priority(state: EmergencyState) -> str:
    return state.get("route") or "direct"


def _node_handoff(state: EmergencyState) -> Dict[str, Any]:
    understanding = EmergencyUnderstanding(**state["understanding"])
    safety = SafetyAssessment(**state["safety"])
    priority = PriorityAssessment(**state["priority"])
    handoff = HandoffAgent().run(understanding, safety, priority)
    analyze_result = pipeline.build_analyze_result(
        understanding, safety, priority, state.get("context")
    )
    return {"handoff": handoff.model_dump(), "analyze_result": analyze_result}


# --------------------------------------------------------------------------- #
# Build / run
# --------------------------------------------------------------------------- #
def build_emergency_graph():
    """Compile (and cache) the LangGraph. Raises ImportError if langgraph is missing."""
    global _COMPILED
    if _COMPILED is not None:
        return _COMPILED

    from langgraph.graph import END, START, StateGraph

    builder = StateGraph(EmergencyState)
    builder.add_node("understand", _node_understand)
    builder.add_node("safety", _node_safety)
    builder.add_node("priority", _node_priority)
    builder.add_node("handoff", _node_handoff)

    builder.add_edge(START, "understand")
    builder.add_edge("understand", "safety")
    builder.add_edge("safety", "priority")
    builder.add_conditional_edges(
        "priority",
        _route_after_priority,
        {"relief": "handoff", "direct": "handoff"},
    )
    builder.add_edge("handoff", END)

    _COMPILED = builder.compile()
    return _COMPILED


def run_emergency_graph(message: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Run the compiled graph and return the AnalyzeResponse-shaped result dict."""
    graph = build_emergency_graph()
    initial: EmergencyState = {"original_message": message, "context": context or {}}
    final_state = graph.invoke(initial)
    result = final_state.get("analyze_result")
    if not isinstance(result, dict):
        raise RuntimeError("LangGraph did not produce an analyze_result.")
    return result
