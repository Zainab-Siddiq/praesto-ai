"""Unit tests for the Priority Agent / deterministic priority rules (offline)."""

from app.agents.emergency_agent import UnderstandingAgent
from app.agents.priority_agent import PriorityAgent
from app.rules.safety_rules import evaluate_safety
from app.schemas.enums import PriorityLevel


def _priority_for(message: str):
    u = UnderstandingAgent().run(message)
    safety = evaluate_safety(u)
    return PriorityAgent().run(u, safety)


def test_trapped_people_is_critical():
    p = _priority_for("There is a fire and two people are trapped.")
    assert p.priority == PriorityLevel.P1
    assert p.requires_human_review is True
    assert p.reasons  # must be explainable


def test_unconscious_is_critical():
    p = _priority_for("My neighbour is unconscious and not breathing.")
    assert p.priority == PriorityLevel.P1


def test_insufficient_information_is_unknown():
    p = _priority_for("Please help quickly")
    assert p.priority == PriorityLevel.UNKNOWN


def test_non_urgent_request_is_low():
    p = _priority_for("My child has a minor injury, just a small scrape.")
    assert p.priority == PriorityLevel.P4


def test_flood_without_life_safety_is_high():
    p = _priority_for("The street is flooding and some families need help.")
    assert p.priority == PriorityLevel.P2


def test_safety_flag_cannot_be_downgraded():
    # Even a message that also sounds routine keeps P1 when a life-safety flag fires.
    p = _priority_for("Minor issue but a person is trapped under debris.")
    assert p.priority == PriorityLevel.P1
