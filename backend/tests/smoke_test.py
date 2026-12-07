"""
Full End-to-End Backend Smoke Test (Phase 5 - Step 14).

Uses `httpx.AsyncClient` to execute the complete backend workflow without any frontend:
    create -> share -> appears in /requests -> suggest -> approve -> timeline

Crucially, after EVERY HTTP step, it queries the configured PostgreSQL database
directly via SQLAlchemy to verify the persisted rows (never trusting a 200 status
alone) and writes a full request/response + DB-state report to `docs/SMOKE_TEST.md`.

Run from `backend/`:
    python -m tests.smoke_test
"""

import asyncio
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

import httpx
from sqlalchemy.orm import Session

import app.models  # noqa: F401
from app.database.session import SessionLocal, init_db
from app.main import app
from app.models.emergency import EmergencyCase, Location
from app.models.relief import Assignment, Resource, Volunteer
from app.models.timeline import TimelineEvent
from app.seed import run_seed


def _pretty(obj: Any) -> str:
    """Format JSON cleanly for the recorded smoke test markdown log."""
    return json.dumps(obj, indent=2, default=str)


async def run_smoke_test() -> Path:
    """Execute Step 14 end-to-end smoke test and write `docs/SMOKE_TEST.md`."""
    init_db()
    run_seed()

    log_lines: List[str] = [
        "# RescueFlow AI — Backend Smoke Test Record (Step 14)",
        "",
        f"- **Executed at (UTC):** {datetime.now(timezone.utc).isoformat()}",
        "- **Flow verified:** `create -> share -> /requests -> suggest -> approve -> timeline`",
        "- **Verification rule:** HTTP responses AND live PostgreSQL rows verified after every step.",
        "",
    ]

    def record_step(
        step_num: int,
        title: str,
        method: str,
        path: str,
        req_body: Any,
        resp: httpx.Response,
        db_check: Dict[str, Any],
    ) -> None:
        log_lines.extend(
            [
                f"## Step {step_num}: {title}",
                f"- **Request:** `{method} {path}`",
                "```json",
                _pretty(req_body) if req_body is not None else "null",
                "```",
                f"- **Response Status:** `{resp.status_code}`",
                "```json",
                _pretty(resp.json()),
                "```",
                "- **Verified Database Row State:**",
                "```json",
                _pretty(db_check),
                "```",
                "",
            ]
        )

    db: Session = SessionLocal()
    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://smoke-test") as client:
            # 0. Obtain coordinator auth token
            token_resp = await client.post(
                "/api/auth/token",
                json={"email": "coordinator@rescueflow.local"},
            )
            assert token_resp.status_code == 200, token_resp.text
            coord_headers = {"Authorization": f"Bearer {token_resp.json()['access_token']}"}

            # 1. CREATE CASE
            create_payload = {
                "category": "fire",
                "description": "[SMOKE TEST] Electrical fire in storage room; two people trapped.",
                "priority": "P1",
                "people_affected": 2,
                "incident_details": {
                    "age": None,
                    "relationship": "witness",
                    "conscious": True,
                    "breathing": None,
                    "bleeding": False,
                    "injury": None,
                    "additional_information": "Smoke test verification case",
                },
                "location": {
                    "latitude": 24.8612,
                    "longitude": 67.0055,
                    "address": "Smoke Test Ave, Sector 1",
                    "shared_by_user": False,
                },
            }
            r_create = await client.post("/api/emergency/create", json=create_payload)
            assert r_create.status_code == 201, r_create.text
            case_id = r_create.json()["id"]

            db.expire_all()
            db_case = db.get(EmergencyCase, case_id)
            db_loc = db.query(Location).filter(Location.case_id == case_id).first()
            assert db_case is not None and db_case.is_shared is False
            assert db_loc is not None and db_loc.shared_by_user is False
            record_step(
                1,
                "Create Emergency Case",
                "POST",
                "/api/emergency/create",
                create_payload,
                r_create,
                {
                    "emergency_cases": {
                        "id": db_case.id,
                        "case_code": db_case.case_code,
                        "priority": db_case.priority,
                        "status": db_case.status,
                        "is_shared": db_case.is_shared,
                    },
                    "locations": {
                        "id": db_loc.id,
                        "shared_by_user": db_loc.shared_by_user,
                    },
                },
            )

            # 2. SHARE CASE WITH CONSENT
            share_payload = {"consent_given": True, "share_location": True}
            r_share = await client.post(f"/api/emergency/{case_id}/share", json=share_payload)
            assert r_share.status_code == 200, r_share.text

            db.expire_all()
            db_case = db.get(EmergencyCase, case_id)
            db_loc = db.query(Location).filter(Location.case_id == case_id).first()
            assert db_case is not None and db_case.is_shared is True
            assert db_loc is not None and db_loc.shared_by_user is True
            record_step(
                2,
                "Share Case with Explicit Consent",
                "POST",
                f"/api/emergency/{case_id}/share",
                share_payload,
                r_share,
                {
                    "emergency_cases.is_shared": db_case.is_shared,
                    "locations.shared_by_user": db_loc.shared_by_user,
                },
            )

            # 3. VERIFY CASE APPEARS IN /api/requests
            r_reqs = await client.get("/api/requests", headers=coord_headers)
            assert r_reqs.status_code == 200, r_reqs.text
            assert any(item["id"] == case_id for item in r_reqs.json())
            shared_count = db.query(EmergencyCase).filter(EmergencyCase.is_shared.is_(True)).count()
            record_step(
                3,
                "Verify Shared Case Appears in Coordinator Requests",
                "GET",
                "/api/requests",
                None,
                r_reqs,
                {
                    "db_shared_case_count": shared_count,
                    "case_present_in_response": True,
                },
            )

            # 4. SUGGEST ASSIGNMENT
            suggest_payload = {"case_id": case_id}
            r_suggest = await client.post(
                "/api/assignments/suggest",
                json=suggest_payload,
                headers=coord_headers,
            )
            assert r_suggest.status_code == 200, r_suggest.text
            assignment_id = r_suggest.json()["suggestions"][0]["id"]

            db.expire_all()
            db_assign = db.get(Assignment, assignment_id)
            assert db_assign is not None and db_assign.status == "pending"
            assert db_assign.approved_by is None
            stock_before = (
                db.get(Resource, db_assign.resource_id).available_quantity
                if db_assign.resource_id
                else None
            )
            record_step(
                4,
                "Suggest Pending Assignment (No Stock Mutation)",
                "POST",
                "/api/assignments/suggest",
                suggest_payload,
                r_suggest,
                {
                    "assignment": {
                        "id": db_assign.id,
                        "status": db_assign.status,
                        "approved_by": db_assign.approved_by,
                        "resource_id": db_assign.resource_id,
                        "quantity": db_assign.quantity,
                        "volunteer_id": db_assign.volunteer_id,
                    },
                    "resource_available_quantity_before_approval": stock_before,
                },
            )

            # 5. APPROVE ASSIGNMENT (COORDINATOR-ONLY)
            r_approve = await client.post(
                f"/api/assignments/{assignment_id}/approve",
                headers=coord_headers,
            )
            assert r_approve.status_code == 200, r_approve.text

            db.expire_all()
            db_assign = db.get(Assignment, assignment_id)
            assert db_assign is not None and db_assign.status == "approved"
            assert db_assign.approved_by is not None
            stock_after = (
                db.get(Resource, db_assign.resource_id).available_quantity
                if db_assign.resource_id
                else None
            )
            if stock_before is not None:
                assert stock_after == stock_before - db_assign.quantity
            vol_row = (
                db.get(Volunteer, db_assign.volunteer_id)
                if db_assign.volunteer_id
                else None
            )
            record_step(
                5,
                "Approve Assignment (Deterministic Stock Decrement)",
                "POST",
                f"/api/assignments/{assignment_id}/approve",
                None,
                r_approve,
                {
                    "assignment": {
                        "id": db_assign.id,
                        "status": db_assign.status,
                        "approved_by": db_assign.approved_by,
                    },
                    "resource_available_quantity_after_approval": stock_after,
                    "volunteer_status": vol_row.status if vol_row else None,
                },
            )

            # 6. VERIFY TIMELINE
            r_tl = await client.get(f"/api/emergency/{case_id}/timeline")
            assert r_tl.status_code == 200, r_tl.text

            db.expire_all()
            db_events = (
                db.query(TimelineEvent)
                .filter(TimelineEvent.case_id == case_id)
                .order_by(TimelineEvent.created_at.asc(), TimelineEvent.id.asc())
                .all()
            )
            event_types = [e.event_type for e in db_events]
            assert event_types == [
                "case_created",
                "case_shared",
                "assignment_suggested",
                "assignment_approved",
            ], event_types
            record_step(
                6,
                "Verify Chronological Case Timeline",
                "GET",
                f"/api/emergency/{case_id}/timeline",
                None,
                r_tl,
                {
                    "db_timeline_event_count": len(db_events),
                    "db_event_types_ordered": event_types,
                },
            )

        out_path = Path(__file__).resolve().parent.parent.parent / "docs" / "SMOKE_TEST.md"
        out_path.write_text("\n".join(log_lines), encoding="utf-8")
        print(f"SMOKE TEST PASSED! Recorded full run to: {out_path}")
        return out_path
    finally:
        db.close()


if __name__ == "__main__":
    asyncio.run(run_smoke_test())
