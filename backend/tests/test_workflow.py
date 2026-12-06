"""
End-to-end tests for the M2 workflow seam (offline, deterministic path).

These exercise the same functions M1's API calls, and confirm the output still
matches M1's frozen `AnalyzeResponse` contract.
"""

from app.schemas.emergency import AnalyzeResponse
from app.services.ai import run_emergency_workflow, suggest_assignments
from app.workflows.assignment_workflow import invoke_assignment_workflow
from app.workflows.emergency_workflow import invoke_emergency_workflow


def test_fire_scenario_end_to_end():
    result = invoke_emergency_workflow(
        "There is a fire and two people are trapped.", {"location": None}
    )
    assert result["category"] == "fire"
    assert result["priority"] == "P1"
    assert result["immediate_action_required"] is True
    assert "location" in result["missing_information"]
    # Must validate against M1's frozen contract.
    AnalyzeResponse.model_validate(result)


def test_unclear_scenario_stays_unknown():
    result = invoke_emergency_workflow("Please help quickly", {"location": None})
    assert result["priority"] == "Unknown"
    assert result["category"] is None
    assert result["immediate_action_required"] is False
    assert "location" in result["missing_information"]
    AnalyzeResponse.model_validate(result)


def test_location_present_removes_location_from_missing():
    result = invoke_emergency_workflow(
        "There is a fire and two people are trapped.",
        {"location": {"latitude": 24.86, "longitude": 67.0, "address": "10 Demo St"}},
    )
    assert "location" not in result["missing_information"]


def test_seam_run_emergency_workflow_matches_contract():
    result = run_emergency_workflow("There is a fire and two people are trapped.", {})
    AnalyzeResponse.model_validate(result)
    assert result["priority"] == "P1"


def test_assignment_workflow_produces_valid_first_suggestion():
    case = {"id": 1, "category": "fire", "people_affected": 2}
    resources = [
        {"id": 5, "name": "Portable Fire Extinguisher", "category": "fire", "available_quantity": 20},
    ]
    volunteers = [
        {"id": 2, "name": "Sam", "skills": ["search_rescue", "fire_safety"], "availability": True, "status": "available"},
    ]
    out = invoke_assignment_workflow(case, resources, volunteers)
    assert out["case_id"] == 1
    first = out["suggestions"][0]
    assert first["resource_id"] == 5
    assert first["quantity"] == 2
    assert first["volunteer_id"] == 2


def test_seam_suggest_assignments_contract():
    case = {"id": 7, "category": "flood", "people_affected": 3}
    resources = [{"id": 1, "name": "Drinking Water", "category": "water", "available_quantity": 100}]
    volunteers = []
    out = suggest_assignments(case, resources, volunteers)
    assert out["case_id"] == 7
    assert isinstance(out["suggestions"], list)
    assert out["suggestions"][0]["resource_id"] == 1
    assert out["suggestions"][0]["quantity"] == 3
