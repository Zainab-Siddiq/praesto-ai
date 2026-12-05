"""Unit tests for the Volunteer Agent (eligibility + skill matching)."""

from app.agents.volunteer_agent import VolunteerAgent

VOLUNTEERS = [
    {"id": 1, "name": "Alex", "skills": ["first_aid", "triage"], "availability": True, "status": "available"},
    {"id": 2, "name": "Sam", "skills": ["search_rescue", "fire_safety"], "availability": True, "status": "available"},
    {"id": 3, "name": "Jordan", "skills": ["logistics"], "availability": False, "status": "unavailable"},
]


def test_fire_prefers_fire_skilled_volunteer():
    rec = VolunteerAgent().run("fire", VOLUNTEERS)
    assert rec.requires_human_approval is True
    assert rec.recommended[0].volunteer_id == 2
    assert "fire_safety" in rec.recommended[0].matched_skills


def test_unavailable_volunteers_are_excluded():
    rec = VolunteerAgent().run("fire", VOLUNTEERS)
    recommended_ids = [v.volunteer_id for v in rec.recommended]
    assert 3 not in recommended_ids  # Jordan is unavailable


def test_no_skill_match_still_offers_available_volunteers():
    rec = VolunteerAgent().run("missing_person", [VOLUNTEERS[0]])  # Alex has no search_rescue
    assert len(rec.recommended) == 1
    assert rec.recommended[0].volunteer_id == 1
    assert rec.recommended[0].matched_skills == []


def test_no_volunteers_returns_empty():
    rec = VolunteerAgent().run("fire", [])
    assert rec.recommended == []
