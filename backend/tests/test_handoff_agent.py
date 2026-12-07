"""Unit tests for the Handoff Agent (factual aggregation, no fabrication)."""

from app.agents.emergency_agent import UnderstandingAgent
from app.agents.handoff_agent import HandoffAgent
from app.agents.priority_agent import PriorityAgent
from app.rules.safety_rules import evaluate_safety
from app.schemas.enums import PriorityLevel


def _build(message: str):
    u = UnderstandingAgent().run(message)
    s = evaluate_safety(u)
    p = PriorityAgent().run(u, s)
    return u, s, p


def test_handoff_reflects_facts_only():
    u, s, p = _build("There is a fire and two people are trapped.")
    h = HandoffAgent().run(u, s, p)
    assert h.category == "fire"
    assert h.priority == PriorityLevel.P1
    assert h.people_affected == 2
    assert h.requires_human_approval is True
    # Nothing was passed for resources/volunteers -> must stay empty (not invented).
    assert h.required_resources == []
    assert h.recommended_volunteers == []
    assert "coordinator" in h.recommended_action.lower()


def test_handoff_does_not_change_priority():
    u, s, p = _build("Please help quickly")
    h = HandoffAgent().run(u, s, p)
    assert h.priority == p.priority  # unchanged
    assert h.category is None
