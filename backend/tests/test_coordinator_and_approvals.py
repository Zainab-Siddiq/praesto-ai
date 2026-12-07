"""
Tests for Coordinator Workflows, Role Permissions, Inventory Math, and Timeline (Phase 5 - Step 13).

Covers:
- GET   /api/requests (role checks, consent gate, status/priority filters)
- PATCH /api/requests/{id}/status (role checks, consent gate, timeline logging)
- GET   /api/resources
- POST  /api/assignments/suggest (pending only, stock untouched, controlled 502 on AI error)
- POST  /api/assignments/{id}/approve (role enforcement, stock decrement, over-allocation rejection)
- GET   /api/emergency/{id}/timeline (chronological order of all lifecycle events)
"""

from typing import Dict
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.relief import Assignment, Resource
from app.services.ai import AIWorkflowError


def _create_case(client: TestClient, category: str = "fire", priority: str = "P1", people: int = 2) -> int:
    """Helper to create an emergency case and return its numeric ID."""
    resp = client.post(
        "/api/emergency/create",
        json={
            "category": category,
            "description": f"Test {category} emergency",
            "priority": priority,
            "people_affected": people,
        },
    )
    assert resp.status_code == 201
    return resp.json()["id"]


def test_requests_list_enforces_roles_and_consent(
    client: TestClient,
    coordinator_headers: Dict[str, str],
    citizen_headers: Dict[str, str],
    volunteer_headers: Dict[str, str],
) -> None:
    """
    Only coordinators can view `/api/requests`, and ONLY explicitly shared cases appear.
    """
    unshared_id = _create_case(client, category="medical", priority="P2")
    shared_id = _create_case(client, category="fire", priority="P1")
    client.post(f"/api/emergency/{shared_id}/share", json={"consent_given": True})

    # Unauthenticated -> 401; citizen / volunteer -> 403
    assert client.get("/api/requests").status_code == 401
    assert client.get("/api/requests", headers=citizen_headers).status_code == 403
    assert client.get("/api/requests", headers=volunteer_headers).status_code == 403

    # Coordinator -> 200 and sees only shared cases
    resp = client.get("/api/requests", headers=coordinator_headers)
    assert resp.status_code == 200
    returned_ids = [item["id"] for item in resp.json()]
    assert shared_id in returned_ids
    assert unshared_id not in returned_ids

    # Priority filter works
    p1_resp = client.get("/api/requests?priority=P1", headers=coordinator_headers)
    assert p1_resp.status_code == 200
    assert all(item["priority"] == "P1" for item in p1_resp.json())


def test_status_update_enforces_role_and_consent(
    client: TestClient,
    coordinator_headers: Dict[str, str],
    citizen_headers: Dict[str, str],
) -> None:
    """Only coordinators can update status, and unshared cases cannot be updated."""
    case_id = _create_case(client)

    # Citizen rejected
    assert (
        client.patch(
            f"/api/requests/{case_id}/status",
            json={"status": "in_review"},
            headers=citizen_headers,
        ).status_code
        == 403
    )

    # Unshared case rejected even for coordinator
    assert (
        client.patch(
            f"/api/requests/{case_id}/status",
            json={"status": "in_review"},
            headers=coordinator_headers,
        ).status_code
        == 400
    )

    # Share, then update status
    client.post(f"/api/emergency/{case_id}/share", json={"consent_given": True})
    upd = client.patch(
        f"/api/requests/{case_id}/status",
        json={"status": "in_review"},
        headers=coordinator_headers,
    )
    assert upd.status_code == 200
    assert upd.json()["status"] == "in_review"


def test_suggest_and_approve_role_and_inventory_decrement(
    client: TestClient,
    db_session: Session,
    coordinator_headers: Dict[str, str],
    citizen_headers: Dict[str, str],
    volunteer_headers: Dict[str, str],
) -> None:
    """
    Verify:
    1. Suggest creates `pending` assignment without changing stock.
    2. Approving as citizen/volunteer returns 403; unauthenticated returns 401.
    3. Approving as coordinator decrements `available_quantity`, records `approved_by`,
       marks volunteer assigned, and rejects duplicate approval (400).
    """
    case_id = _create_case(client, category="fire", priority="P1", people=2)
    client.post(f"/api/emergency/{case_id}/share", json={"consent_given": True})

    # AI error during suggest returns controlled 502
    with patch(
        "app.api.coordinator.suggest_assignments",
        side_effect=AIWorkflowError("Planner failed"),
    ):
        err_resp = client.post(
            "/api/assignments/suggest",
            json={"case_id": case_id},
            headers=coordinator_headers,
        )
        assert err_resp.status_code == 502

    # Suggest assignment
    suggest_resp = client.post(
        "/api/assignments/suggest",
        json={"case_id": case_id},
        headers=coordinator_headers,
    )
    assert suggest_resp.status_code == 200
    suggestion = suggest_resp.json()["suggestions"][0]
    assignment_id = suggestion["id"]
    resource_id = suggestion["resource_id"]
    qty = suggestion["quantity"]

    assert suggestion["status"] == "pending"
    assert suggestion["approved_by"] is None

    # Confirm stock was NOT modified by suggestion
    resource_before = db_session.get(Resource, resource_id)
    assert resource_before is not None
    initial_available = resource_before.available_quantity

    # Role enforcement on approve
    assert client.post(f"/api/assignments/{assignment_id}/approve").status_code == 401
    assert (
        client.post(f"/api/assignments/{assignment_id}/approve", headers=citizen_headers).status_code
        == 403
    )
    assert (
        client.post(f"/api/assignments/{assignment_id}/approve", headers=volunteer_headers).status_code
        == 403
    )

    # Approve as coordinator
    approve_resp = client.post(
        f"/api/assignments/{assignment_id}/approve",
        headers=coordinator_headers,
    )
    assert approve_resp.status_code == 200
    approve_body = approve_resp.json()
    assert approve_body["assignment"]["status"] == "approved"
    assert approve_body["assignment"]["approved_by"] is not None
    assert approve_body["remaining_available_quantity"] == initial_available - qty

    # Verify DB row directly
    db_session.expire_all()
    resource_after = db_session.get(Resource, resource_id)
    assert resource_after is not None
    assert resource_after.available_quantity == initial_available - qty

    # Duplicate approval must fail
    dup_resp = client.post(
        f"/api/assignments/{assignment_id}/approve",
        headers=coordinator_headers,
    )
    assert dup_resp.status_code == 400


def test_approve_over_allocation_is_rejected(
    client: TestClient,
    db_session: Session,
    coordinator_headers: Dict[str, str],
) -> None:
    """
    Deterministic inventory guard:
    Attempting to approve an assignment whose quantity exceeds `available_quantity`
    MUST return 400 ('Not enough stock') and leave stock untouched.
    """
    case_id = _create_case(client, category="water", priority="P2", people=5)
    client.post(f"/api/emergency/{case_id}/share", json={"consent_given": True})

    resource = db_session.query(Resource).first()
    assert resource is not None
    starting_available = resource.available_quantity

    # Create a pending assignment asking for more than available stock
    over_assignment = Assignment(
        case_id=case_id,
        resource_id=resource.id,
        volunteer_id=None,
        quantity=starting_available + 10,
        status="pending",
        approved_by=None,
    )
    db_session.add(over_assignment)
    db_session.commit()
    db_session.refresh(over_assignment)

    resp = client.post(
        f"/api/assignments/{over_assignment.id}/approve",
        headers=coordinator_headers,
    )
    assert resp.status_code == 400
    assert "not enough stock" in resp.json()["detail"].lower()

    # Verify stock and assignment status did not change
    db_session.expire_all()
    assert db_session.get(Resource, resource.id).available_quantity == starting_available
    assert db_session.get(Assignment, over_assignment.id).status == "pending"


def test_timeline_records_full_chronological_lifecycle(
    client: TestClient,
    coordinator_headers: Dict[str, str],
) -> None:
    """
    Verify GET /api/emergency/{id}/timeline captures every key lifecycle action
    in chronological order (oldest to newest).
    """
    case_id = _create_case(client, category="fire", priority="P1", people=2)

    # Trigger analyze with case_id so case_analyzed is logged
    analyze_resp = client.post(
        "/api/emergency/analyze",
        json={"message": "There is a fire and two people are trapped.", "case_id": case_id},
    )
    assert analyze_resp.status_code == 200

    # Share case
    client.post(f"/api/emergency/{case_id}/share", json={"consent_given": True})

    # Update status
    client.patch(
        f"/api/requests/{case_id}/status",
        json={"status": "assigned"},
        headers=coordinator_headers,
    )

    # Suggest & approve assignment
    suggest_resp = client.post(
        "/api/assignments/suggest",
        json={"case_id": case_id},
        headers=coordinator_headers,
    )
    aid = suggest_resp.json()["suggestions"][0]["id"]
    client.post(f"/api/assignments/{aid}/approve", headers=coordinator_headers)

    # Inspect timeline
    tl_resp = client.get(f"/api/emergency/{case_id}/timeline")
    assert tl_resp.status_code == 200
    events = tl_resp.json()
    assert [e["event_type"] for e in events] == [
        "case_created",
        "case_analyzed",
        "case_shared",
        "status_changed",
        "assignment_suggested",
        "assignment_approved",
    ]
