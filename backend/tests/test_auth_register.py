"""
Tests for self-registration and coordinator-approved role elevation.

Covers:
- POST /api/auth/register (citizen default, token issued, duplicate email 409)
- Privilege-escalation guard: requesting coordinator does NOT grant it
- GET  /api/auth/me
- GET  /api/auth/role-requests (coordinator-only)
- POST /api/auth/role-requests/{id}/approve (upgrades role; re-login gets new access)
- POST /api/auth/role-requests/{id}/reject (role unchanged)
"""

from typing import Dict

from fastapi.testclient import TestClient


def _token_headers(client: TestClient, email: str) -> Dict[str, str]:
    resp = client.post("/api/auth/token", json={"email": email})
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_register_creates_citizen_and_issues_token(client: TestClient) -> None:
    resp = client.post(
        "/api/auth/register",
        json={"name": "New Citizen", "email": "citizen.new@example.com"},
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["user"]["role"] == "citizen"
    assert body["role_request"] is None
    assert body["access_token"]

    # The issued token identifies the new citizen via /me
    headers = {"Authorization": f"Bearer {body['access_token']}"}
    me = client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email"] == "citizen.new@example.com"
    assert me.json()["role"] == "citizen"


def test_register_duplicate_email_is_rejected(client: TestClient) -> None:
    payload = {"name": "Dup", "email": "dup@example.com"}
    assert client.post("/api/auth/register", json=payload).status_code == 201
    assert client.post("/api/auth/register", json=payload).status_code == 409


def test_register_also_rejects_seeded_email(client: TestClient) -> None:
    resp = client.post(
        "/api/auth/register",
        json={"name": "Clash", "email": "coordinator@rescueflow.local"},
    )
    assert resp.status_code == 409


def test_requesting_coordinator_does_not_self_grant(client: TestClient) -> None:
    resp = client.post(
        "/api/auth/register",
        json={"name": "Wants Power", "email": "wannabe@example.com", "requested_role": "coordinator"},
    )
    assert resp.status_code == 201
    body = resp.json()
    # Still only a citizen; a pending request was opened instead.
    assert body["user"]["role"] == "citizen"
    assert body["role_request"]["status"] == "pending"
    assert body["role_request"]["requested_role"] == "coordinator"

    # Their token cannot reach coordinator-only endpoints.
    headers = {"Authorization": f"Bearer {body['access_token']}"}
    assert client.get("/api/requests", headers=headers).status_code == 403


def test_coordinator_approves_and_user_gains_access_after_relogin(
    client: TestClient,
    coordinator_headers: Dict[str, str],
) -> None:
    reg = client.post(
        "/api/auth/register",
        json={"name": "Future Coord", "email": "future@example.com", "requested_role": "coordinator"},
    ).json()
    request_id = reg["role_request"]["id"]

    # Coordinator sees the pending request
    listing = client.get("/api/auth/role-requests?status=pending", headers=coordinator_headers)
    assert listing.status_code == 200
    assert any(r["id"] == request_id for r in listing.json())

    # Approve it
    approve = client.post(
        f"/api/auth/role-requests/{request_id}/approve", headers=coordinator_headers
    )
    assert approve.status_code == 200
    assert approve.json()["user"]["role"] == "coordinator"
    assert approve.json()["role_request"]["status"] == "approved"

    # Old token was citizen-level; a fresh login now yields coordinator access.
    new_headers = _token_headers(client, "future@example.com")
    assert client.get("/api/requests", headers=new_headers).status_code == 200

    # Re-approving the same request is rejected.
    assert client.post(
        f"/api/auth/role-requests/{request_id}/approve", headers=coordinator_headers
    ).status_code == 400


def test_reject_leaves_role_unchanged(
    client: TestClient,
    coordinator_headers: Dict[str, str],
) -> None:
    reg = client.post(
        "/api/auth/register",
        json={"name": "Denied", "email": "denied@example.com", "requested_role": "volunteer"},
    ).json()
    request_id = reg["role_request"]["id"]

    rej = client.post(
        f"/api/auth/role-requests/{request_id}/reject", headers=coordinator_headers
    )
    assert rej.status_code == 200
    assert rej.json()["role_request"]["status"] == "rejected"

    # Still a citizen after rejection.
    headers = _token_headers(client, "denied@example.com")
    assert client.get("/api/auth/me", headers=headers).json()["role"] == "citizen"


def test_non_coordinator_cannot_manage_role_requests(
    client: TestClient,
    citizen_headers: Dict[str, str],
) -> None:
    assert client.get("/api/auth/role-requests", headers=citizen_headers).status_code == 403
    assert client.get("/api/auth/role-requests").status_code == 401
    assert (
        client.post("/api/auth/role-requests/1/approve", headers=citizen_headers).status_code
        == 403
    )
