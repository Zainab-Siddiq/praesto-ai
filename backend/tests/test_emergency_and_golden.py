"""
Tests for Health, Golden AI Case, Citizen Emergency Lifecycle, and Facilities (Phase 5 - Step 13).

Covers:
- GET  /health
- POST /api/emergency/analyze (golden P1 fire test, unknown-stays-null, controlled 502 on AI failure)
- POST /api/emergency/create
- GET  /api/emergency/{id}
- POST /api/emergency/{id}/share (explicit consent enforcement)
- GET  /api/facilities/nearby (distance sorting + no live availability claims)
"""

from unittest.mock import patch

from fastapi.testclient import TestClient

from app.services.ai import AIWorkflowError


def test_health_check(client: TestClient) -> None:
    """GET /health returns 200 and {'status': 'ok'}."""
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_golden_fire_case(client: TestClient) -> None:
    """
    Golden Test (Step 13):
    Analyzing a critical fire with trapped people MUST return priority 'P1'
    and keep missing location listed rather than inventing one.
    """
    r = client.post(
        "/api/emergency/analyze",
        json={"message": "There is a fire and two people are trapped."},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["priority"] == "P1"
    assert body["category"] == "fire"
    assert body["immediate_action_required"] is True
    assert "location" in body["missing_information"]


def test_analyze_unclear_message_does_not_fabricate_facts(client: TestClient) -> None:
    """Unclear messages must stay Unknown/null rather than guessing priority or category."""
    r = client.post(
        "/api/emergency/analyze",
        json={"message": "Please help quickly", "location": None},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["priority"] == "Unknown"
    assert body["category"] is None
    assert body["immediate_action_required"] is False
    assert "location" in body["missing_information"]


def test_analyze_ai_failure_returns_controlled_error(client: TestClient) -> None:
    """On AI workflow failure, endpoint returns 502 and never fabricates emergency data."""
    with patch(
        "app.api.emergency.run_emergency_workflow",
        side_effect=AIWorkflowError("Upstream AI timeout"),
    ):
        r = client.post(
            "/api/emergency/analyze",
            json={"message": "There is a fire"},
        )
    assert r.status_code == 502
    assert "Upstream AI timeout" in r.json()["detail"]


def test_create_retrieve_and_share_case_lifecycle(client: TestClient) -> None:
    """
    Verify citizen flow:
    1. Create stores case + incident_details + location with `is_shared=False`.
    2. Retrieve returns full case and initial `case_created` timeline event.
    3. Share rejects `consent_given=False` (400) and succeeds on `consent_given=True` (200).
    """
    create_payload = {
        "category": "fire",
        "description": "Smoke in apartment stairwell",
        "priority": "P1",
        "people_affected": 3,
        "incident_details": {
            "age": None,
            "relationship": "neighbor",
            "conscious": True,
            "breathing": None,
            "bleeding": False,
            "injury": None,
            "additional_information": "Third floor hallway",
        },
        "location": {
            "latitude": 24.8607,
            "longitude": 67.0011,
            "address": "10 Demo Street",
            "shared_by_user": False,
        },
    }
    create_resp = client.post("/api/emergency/create", json=create_payload)
    assert create_resp.status_code == 201
    created = create_resp.json()
    case_id = created["id"]

    # Case must start unshared until citizen explicitly consents
    assert created["case_code"].startswith("RF-")
    assert created["is_shared"] is False
    assert created["status"] == "new"
    assert created["incident_details"]["age"] is None
    assert len(created["timeline_events"]) == 1
    assert created["timeline_events"][0]["event_type"] == "case_created"

    # Retrieve by ID
    get_resp = client.get(f"/api/emergency/{case_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["case_code"] == created["case_code"]

    # Non-existent case returns 404
    assert client.get("/api/emergency/999999").status_code == 404

    # Explicit consent gate: consent_given=False must be rejected
    denied_share = client.post(
        f"/api/emergency/{case_id}/share",
        json={"consent_given": False, "share_location": True},
    )
    assert denied_share.status_code == 400

    # Valid consent shares case and flips location.shared_by_user
    share_resp = client.post(
        f"/api/emergency/{case_id}/share",
        json={"consent_given": True, "share_location": True},
    )
    assert share_resp.status_code == 200
    share_data = share_resp.json()
    assert share_data["is_shared"] is True
    assert share_data["location_shared"] is True

    # Confirm persisted flags via GET
    after_share = client.get(f"/api/emergency/{case_id}").json()
    assert after_share["is_shared"] is True
    assert after_share["locations"][0]["shared_by_user"] is True


def test_nearby_facilities_sorted_and_disclaimed(client: TestClient) -> None:
    """GET /api/facilities/nearby returns verified seed entries sorted by distance."""
    r = client.get("/api/facilities/nearby?lat=24.86&lng=67.00")
    assert r.status_code == 200
    facilities = r.json()
    assert len(facilities) >= 3
    distances = [f["distance_km"] for f in facilities]
    assert distances == sorted(distances)
    assert all(f["verified"] is True for f in facilities)
    assert all("does not indicate live" in f["disclaimer"].lower() for f in facilities)
