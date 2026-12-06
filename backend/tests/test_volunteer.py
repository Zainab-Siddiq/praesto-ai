"""
Tests for the Volunteer portal (`/api/volunteer/*`).

Covers:
- Lazy profile creation on first access + idempotency
- Role enforcement (only `volunteer`; 401 without a token; 403 for citizens)
- Profile updates (skills / phone / availability / location)
- Listing only coordinator-APPROVED assignments (pending ones stay hidden)
- Accept -> en route -> on scene -> complete flow and progress history
- Decline frees the volunteer back to the available pool
- A volunteer cannot act on an assignment that belongs to someone else
- Location privacy: address/coords surface only when the citizen shared location
"""

from typing import Dict

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.emergency import EmergencyCase, Location
from app.models.relief import Assignment, Volunteer

_CASE_SEQ = [0]


def _make_assignment(
    db: Session,
    volunteer_id: int,
    *,
    status: str = "approved",
    shared_location: bool = True,
) -> Assignment:
    """Insert a case (+location) and an assignment to `volunteer_id` directly."""
    _CASE_SEQ[0] += 1
    case = EmergencyCase(
        case_code=f"RF-TEST-{_CASE_SEQ[0]:04d}",
        category="medical",
        description="Trapped resident needs a first-aid check.",
        priority="P2",
        status="assigned",
        people_affected=2,
        is_shared=True,
    )
    db.add(case)
    db.flush()
    db.add(
        Location(
            case_id=case.id,
            latitude=24.8607,
            longitude=67.0011,
            address="12 Test Street, Sector 4",
            shared_by_user=shared_location,
        )
    )
    assignment = Assignment(
        case_id=case.id,
        volunteer_id=volunteer_id,
        resource_id=None,
        quantity=0,
        status=status,
        approved_by=None,
    )
    db.add(assignment)
    db.commit()
    db.refresh(assignment)
    return assignment


def _my_volunteer_id(client: TestClient, headers: Dict[str, str]) -> int:
    resp = client.get("/api/volunteer/me", headers=headers)
    assert resp.status_code == 200, resp.text
    return resp.json()["id"]


# --------------------------------------------------------------------------- #
# Profile & role enforcement
# --------------------------------------------------------------------------- #
def test_me_creates_profile_and_is_idempotent(
    client: TestClient, volunteer_headers: Dict[str, str]
) -> None:
    first = client.get("/api/volunteer/me", headers=volunteer_headers)
    assert first.status_code == 200, first.text
    body = first.json()
    assert body["availability"] is True
    assert body["status"] == "available"
    assert body["name"]

    second = client.get("/api/volunteer/me", headers=volunteer_headers)
    assert second.status_code == 200
    # Same underlying volunteer profile every time (no duplicates).
    assert second.json()["id"] == body["id"]


def test_me_requires_volunteer_role(
    client: TestClient, citizen_headers: Dict[str, str]
) -> None:
    assert client.get("/api/volunteer/me").status_code == 401
    assert client.get("/api/volunteer/me", headers=citizen_headers).status_code == 403


def test_update_profile(client: TestClient, volunteer_headers: Dict[str, str]) -> None:
    resp = client.patch(
        "/api/volunteer/me",
        headers=volunteer_headers,
        json={
            "skills": ["first_aid", "triage"],
            "phone": "+92 300 1112222",
            "availability": False,
            "latitude": 24.861,
            "longitude": 67.002,
        },
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["skills"] == ["first_aid", "triage"]
    assert body["phone"] == "+92 300 1112222"
    assert body["availability"] is False
    assert body["status"] == "unavailable"

    # Persisted across requests.
    again = client.get("/api/volunteer/me", headers=volunteer_headers).json()
    assert again["skills"] == ["first_aid", "triage"]
    assert again["availability"] is False


# --------------------------------------------------------------------------- #
# Assignments listing & visibility
# --------------------------------------------------------------------------- #
def test_only_approved_assignments_are_listed(
    client: TestClient, volunteer_headers: Dict[str, str], db_session: Session
) -> None:
    vol_id = _my_volunteer_id(client, volunteer_headers)
    approved = _make_assignment(db_session, vol_id, status="approved")
    _make_assignment(db_session, vol_id, status="pending")  # must stay hidden

    resp = client.get("/api/volunteer/assignments", headers=volunteer_headers)
    assert resp.status_code == 200, resp.text
    ids = [a["id"] for a in resp.json()]
    assert approved.id in ids
    assert len(ids) == 1  # pending one is not shown


def test_full_accept_progress_complete_flow(
    client: TestClient, volunteer_headers: Dict[str, str], db_session: Session
) -> None:
    vol_id = _my_volunteer_id(client, volunteer_headers)
    a = _make_assignment(db_session, vol_id, status="approved", shared_location=True)

    # Accept
    acc = client.post(f"/api/volunteer/assignments/{a.id}/accept", headers=volunteer_headers)
    assert acc.status_code == 200, acc.text
    assert acc.json()["assignment"]["current_stage"] == "accepted"
    # Shared location is surfaced to the responding volunteer.
    case = acc.json()["assignment"]["case"]
    assert case["location_shared"] is True
    assert case["address"] == "12 Test Street, Sector 4"

    # En route
    enr = client.post(
        f"/api/volunteer/assignments/{a.id}/progress",
        headers=volunteer_headers,
        json={"stage": "en_route"},
    )
    assert enr.status_code == 200, enr.text
    assert enr.json()["assignment"]["current_stage"] == "en_route"

    # On scene
    ons = client.post(
        f"/api/volunteer/assignments/{a.id}/progress",
        headers=volunteer_headers,
        json={"stage": "on_scene", "note": "Arrived, assessing."},
    )
    assert ons.status_code == 200, ons.text

    # Complete
    done = client.post(f"/api/volunteer/assignments/{a.id}/complete", headers=volunteer_headers)
    assert done.status_code == 200, done.text
    out = done.json()["assignment"]
    assert out["status"] == "completed"
    assert out["current_stage"] == "completed"
    assert [s["stage"] for s in out["progress"]] == [
        "accepted",
        "en_route",
        "on_scene",
        "completed",
    ]

    # Completed volunteer is freed and cannot act again.
    me = client.get("/api/volunteer/me", headers=volunteer_headers).json()
    assert me["availability"] is True
    assert me["status"] == "available"
    assert (
        client.post(f"/api/volunteer/assignments/{a.id}/accept", headers=volunteer_headers).status_code
        == 409
    )


def test_invalid_progress_stage_rejected(
    client: TestClient, volunteer_headers: Dict[str, str], db_session: Session
) -> None:
    vol_id = _my_volunteer_id(client, volunteer_headers)
    a = _make_assignment(db_session, vol_id, status="approved")
    resp = client.post(
        f"/api/volunteer/assignments/{a.id}/progress",
        headers=volunteer_headers,
        json={"stage": "completed"},  # not allowed via /progress
    )
    assert resp.status_code == 400


def test_decline_frees_volunteer(
    client: TestClient, volunteer_headers: Dict[str, str], db_session: Session
) -> None:
    vol_id = _my_volunteer_id(client, volunteer_headers)
    a = _make_assignment(db_session, vol_id, status="approved")

    resp = client.post(f"/api/volunteer/assignments/{a.id}/decline", headers=volunteer_headers)
    assert resp.status_code == 200, resp.text
    assert resp.json()["assignment"]["current_stage"] == "declined"
    # Assignment stays approved so a coordinator can reassign it.
    assert resp.json()["assignment"]["status"] == "approved"

    me = client.get("/api/volunteer/me", headers=volunteer_headers).json()
    assert me["availability"] is True
    assert me["status"] == "available"


def test_cannot_act_on_someone_elses_assignment(
    client: TestClient, volunteer_headers: Dict[str, str], db_session: Session
) -> None:
    my_id = _my_volunteer_id(client, volunteer_headers)
    other = db_session.query(Volunteer).filter(Volunteer.id != my_id).first()
    assert other is not None
    a = _make_assignment(db_session, other.id, status="approved")

    assert (
        client.get(f"/api/volunteer/assignments/{a.id}", headers=volunteer_headers).status_code
        == 403
    )
    assert (
        client.post(f"/api/volunteer/assignments/{a.id}/accept", headers=volunteer_headers).status_code
        == 403
    )


def test_unshared_location_is_hidden(
    client: TestClient, volunteer_headers: Dict[str, str], db_session: Session
) -> None:
    vol_id = _my_volunteer_id(client, volunteer_headers)
    a = _make_assignment(db_session, vol_id, status="approved", shared_location=False)

    detail = client.get(f"/api/volunteer/assignments/{a.id}", headers=volunteer_headers)
    assert detail.status_code == 200, detail.text
    case = detail.json()["case"]
    assert case["location_shared"] is False
    assert case["address"] is None
    assert case["latitude"] is None
