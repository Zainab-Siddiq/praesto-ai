"""
Idempotent Database Seed Script (Phase 3 - Step 11).

Loads clearly fictional demo users, resources, volunteers, and demo emergency cases
into the configured PostgreSQL (or local test) database.

Run from `backend/`:
    python -m app.seed
"""

import json
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from app.config import settings
from app.database.session import SessionLocal, init_db
from app.models.emergency import EmergencyCase, IncidentDetail, Location
from app.models.relief import Assignment, Resource, Volunteer
from app.models.timeline import TimelineEvent
from app.models.user import User
from app.models.volunteer_link import VolunteerLink


def _load_json(filename: str) -> List[Dict[str, Any]]:
    """Read a seed JSON file from `backend/data/seed/`."""
    path = settings.seed_dir / filename
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def seed_users(db: Session) -> Dict[str, User]:
    """Seed fictional demo accounts for citizen, coordinator, and volunteer roles."""
    demo_users = [
        {
            "name": "Maya Coordinator (Demo)",
            "email": "coordinator@rescueflow.local",
            "phone": "+1-555-0101",
            "role": "coordinator",
        },
        {
            "name": "Tariq Citizen (Demo)",
            "email": "citizen@rescueflow.local",
            "phone": "+1-555-0102",
            "role": "citizen",
        },
        {
            "name": "Nadia Volunteer (Demo)",
            "email": "volunteer@rescueflow.local",
            "phone": "+1-555-0103",
            "role": "volunteer",
        },
    ]

    users_by_role: Dict[str, User] = {}
    for item in demo_users:
        existing = db.query(User).filter(User.email == item["email"]).first()
        if existing is None:
            existing = User(**item)
            db.add(existing)
            db.flush()
        users_by_role[item["role"]] = existing
    return users_by_role


def seed_resources(db: Session) -> List[Resource]:
    """Seed fictional relief inventory from `data/seed/resources.json`."""
    items = _load_json("resources.json")
    created_or_existing: List[Resource] = []
    for item in items:
        existing = db.query(Resource).filter(Resource.name == item["name"]).first()
        if existing is None:
            existing = Resource(**item)
            db.add(existing)
            db.flush()
        created_or_existing.append(existing)
    return created_or_existing


def seed_volunteers(db: Session) -> List[Volunteer]:
    """Seed fictional volunteers from `data/seed/volunteers.json`."""
    items = _load_json("volunteers.json")
    created_or_existing: List[Volunteer] = []
    for item in items:
        existing = db.query(Volunteer).filter(Volunteer.name == item["name"]).first()
        if existing is None:
            existing = Volunteer(**item)
            db.add(existing)
            db.flush()
        created_or_existing.append(existing)
    return created_or_existing


def seed_demo_cases(
    db: Session,
    resources: List[Resource],
    volunteers: List[Volunteer],
) -> None:
    """
    Create 3 fictional demo emergency cases so M4's dashboard has immediate content.
    Uses deterministic `case_code` values so re-running `python -m app.seed` is safe.
    """
    demo_cases = [
        {
            "case_code": "RF-DEMO-0001",
            "category": "fire",
            "description": "[DEMO] Kitchen fire reported in apartment block; two occupants need evacuation.",
            "priority": "P1",
            "status": "in_review",
            "people_affected": 2,
            "is_shared": True,
            "incident_details": {
                "age": None,
                "relationship": "neighbor",
                "conscious": True,
                "breathing": True,
                "bleeding": False,
                "injury": None,
                "additional_information": "Simulated demo case for coordinator dashboard.",
            },
            "location": {
                "latitude": 24.8607,
                "longitude": 67.0011,
                "address": "12 Demo Oak Street, Sector 4",
                "shared_by_user": True,
            },
            "create_pending_assignment": True,
        },
        {
            "case_code": "RF-DEMO-0002",
            "category": "flood",
            "description": "[DEMO] Street flooding blocking access; family requesting drinking water.",
            "priority": "P2",
            "status": "new",
            "people_affected": 4,
            "is_shared": True,
            "incident_details": {
                "age": None,
                "relationship": "self",
                "conscious": True,
                "breathing": True,
                "bleeding": False,
                "injury": None,
                "additional_information": "Power out on ground floor (simulated demo data).",
            },
            "location": {
                "latitude": 24.8675,
                "longitude": 67.0185,
                "address": "88 Demo River Lane, Sector 2",
                "shared_by_user": True,
            },
            "create_pending_assignment": False,
        },
        {
            "case_code": "RF-DEMO-0003",
            "category": "medical",
            "description": "[DEMO] Minor ankle sprain reported; citizen has not shared case yet.",
            "priority": "P3",
            "status": "new",
            "people_affected": 1,
            "is_shared": False,
            "incident_details": {
                "age": 34,
                "relationship": "self",
                "conscious": True,
                "breathing": True,
                "bleeding": False,
                "injury": "suspected ankle sprain",
                "additional_information": "Unshared demo case verifying consent filtering.",
            },
            "location": {
                "latitude": 24.8530,
                "longitude": 66.9990,
                "address": "5 Demo Pine Court",
                "shared_by_user": False,
            },
            "create_pending_assignment": False,
        },
    ]

    for spec in demo_cases:
        existing = (
            db.query(EmergencyCase)
            .filter(EmergencyCase.case_code == spec["case_code"])
            .first()
        )
        if existing is not None:
            continue

        case = EmergencyCase(
            case_code=spec["case_code"],
            category=spec["category"],
            description=spec["description"],
            priority=spec["priority"],
            status=spec["status"],
            people_affected=spec["people_affected"],
            is_shared=spec["is_shared"],
        )
        db.add(case)
        db.flush()

        db.add(IncidentDetail(case_id=case.id, **spec["incident_details"]))
        db.add(Location(case_id=case.id, **spec["location"]))
        db.add(
            TimelineEvent(
                case_id=case.id,
                event_type="case_created",
                description=f"Demo case {case.case_code} created",
                created_by="seed",
            )
        )
        if case.is_shared:
            db.add(
                TimelineEvent(
                    case_id=case.id,
                    event_type="case_shared",
                    description=f"Demo case {case.case_code} shared with coordinators",
                    created_by="seed",
                )
            )

        if spec["create_pending_assignment"] and resources and volunteers:
            assignment = Assignment(
                case_id=case.id,
                volunteer_id=volunteers[0].id,
                resource_id=resources[0].id,
                quantity=2,
                status="pending",
                approved_by=None,
            )
            db.add(assignment)
            db.add(
                TimelineEvent(
                    case_id=case.id,
                    event_type="assignment_suggested",
                    description="Demo pending assignment awaiting coordinator approval",
                    created_by="seed",
                )
            )


def seed_volunteer_demo(
    db: Session,
    users_by_role: Dict[str, User],
    resources: List[Resource],
    volunteers: List[Volunteer],
) -> None:
    """
    Give the demo volunteer account an immediate, realistic portal experience:

    - Link the `volunteer@rescueflow.local` user to the first seeded volunteer profile.
    - Create one shared demo case (RF-DEMO-0004) with an APPROVED assignment to that
      volunteer, so the volunteer portal has content to accept -> progress -> complete.

    Idempotent: re-running `python -m app.seed` creates nothing twice.
    """
    volunteer_user = users_by_role.get("volunteer")
    coordinator_user = users_by_role.get("coordinator")
    if volunteer_user is None or not volunteers:
        return

    primary = volunteers[0]

    # 1) Link the volunteer USER account to the volunteer PROFILE (one-to-one).
    link = db.query(VolunteerLink).filter(VolunteerLink.user_id == volunteer_user.id).first()
    if link is None:
        db.add(VolunteerLink(user_id=volunteer_user.id, volunteer_id=primary.id))
        db.flush()

    # 2) Seed one approved demo assignment so the portal is not empty.
    case_code = "RF-DEMO-0004"
    if db.query(EmergencyCase).filter(EmergencyCase.case_code == case_code).first() is not None:
        return

    case = EmergencyCase(
        case_code=case_code,
        category="medical",
        description="[DEMO] Elderly resident needs a first-aid check after a minor fall.",
        priority="P3",
        status="assigned",
        people_affected=1,
        is_shared=True,
    )
    db.add(case)
    db.flush()

    db.add(
        IncidentDetail(
            case_id=case.id,
            age=72,
            relationship="neighbor",
            conscious=True,
            breathing=True,
            bleeding=False,
            injury="possible bruised hip",
            additional_information="Simulated demo case for the volunteer portal.",
        )
    )
    db.add(
        Location(
            case_id=case.id,
            latitude=24.8615,
            longitude=67.0025,
            address="27 Demo Maple Avenue, Sector 4",
            shared_by_user=True,
        )
    )

    resource = resources[0] if resources else None
    assignment = Assignment(
        case_id=case.id,
        volunteer_id=primary.id,
        resource_id=resource.id if resource else None,
        quantity=1 if resource else 0,
        status="approved",
        approved_by=coordinator_user.id if coordinator_user else None,
    )
    db.add(assignment)

    # Mark the volunteer as currently assigned (the portal's complete action frees them).
    primary.availability = False
    primary.status = "assigned"

    for event_type, description in (
        ("case_created", f"Demo case {case.case_code} created"),
        ("case_shared", f"Demo case {case.case_code} shared with coordinators"),
        (
            "assignment_approved",
            f"Demo assignment approved for volunteer '{primary.name}' (portal demo)",
        ),
    ):
        db.add(
            TimelineEvent(
                case_id=case.id,
                event_type=event_type,
                description=description,
                created_by="seed",
            )
        )


def run_seed() -> None:
    """Create tables if needed and populate all fictional seed data."""
    init_db()
    db = SessionLocal()
    try:
        users_by_role = seed_users(db)
        resources = seed_resources(db)
        volunteers = seed_volunteers(db)
        seed_demo_cases(db, resources, volunteers)
        seed_volunteer_demo(db, users_by_role, resources, volunteers)
        db.commit()
        print("Seed data loaded successfully.")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    run_seed()
