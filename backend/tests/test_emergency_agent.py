"""Unit tests for the Emergency Understanding Agent (deterministic, offline)."""

from app.agents.emergency_agent import UnderstandingAgent


def test_fire_with_trapped_people():
    u = UnderstandingAgent().run("There is a fire and two people are trapped.")
    assert u.category == "fire"
    assert u.people_affected == 2
    assert u.people_trapped is True
    assert "active_fire" in u.risk_indicators
    assert "people_trapped" in u.risk_indicators


def test_medical_fall_extracts_without_diagnosing():
    u = UnderstandingAgent().run(
        "My father fell down the stairs. He is conscious but bleeding from his head."
    )
    assert u.category == "medical"
    assert u.consciousness == "conscious"
    assert u.bleeding is True
    # Head bleed without 'severe' must NOT be a life-safety severe_bleeding flag.
    assert "severe_bleeding" not in u.risk_indicators


def test_unclear_message_stays_unknown():
    u = UnderstandingAgent().run("Please help quickly")
    assert u.category is None
    assert "emergency_category" in u.missing_information
    assert u.people_affected is None
    assert u.risk_indicators == []


def test_flood_sets_flood_impact():
    u = UnderstandingAgent().run("The street is flooding and three families need help.")
    assert u.category == "flood"
    assert "flood_impact" in u.risk_indicators
    assert u.people_affected == 3


def test_severe_bleeding_is_flagged():
    u = UnderstandingAgent().run("He has severe bleeding from a deep wound.")
    assert "severe_bleeding" in u.risk_indicators
