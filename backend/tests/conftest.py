"""
Shared pytest fixtures for the RescueFlow AI backend test suite (Phase 5 - Step 13).

Creates an isolated in-memory SQLite database per test function and overrides
FastAPI's `get_db` dependency so automated tests NEVER modify or pollute the
live Supabase/Neon PostgreSQL database.
"""

from typing import Dict, Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401  # Registers all 8 ORM tables on Base.metadata
from app.database.session import Base, get_db
from app.main import app
from app.seed import seed_resources, seed_users, seed_volunteers


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    """
    Create a fresh in-memory SQLite database with all 8 tables and seeded demo
    users, resources, and volunteers for each test.
    """
    test_engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
    Base.metadata.create_all(bind=test_engine)

    # Seed baseline users, resources, and volunteers
    seed_db = TestingSessionLocal()
    seed_users(seed_db)
    seed_resources(seed_db)
    seed_volunteers(seed_db)
    seed_db.commit()
    seed_db.close()

    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=test_engine)


@pytest.fixture()
def client(db_session: Session) -> Generator[TestClient, None, None]:
    """
    Provide a FastAPI `TestClient` (backed by `httpx`) wired to the isolated
    test database session.
    """

    def _override_get_db() -> Generator[Session, None, None]:
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def _auth_headers_for(client: TestClient, email: str) -> Dict[str, str]:
    """Helper to fetch an MVP signed bearer token for a seeded user."""
    resp = client.post("/api/auth/token", json={"email": email})
    assert resp.status_code == 200, f"Failed to issue test token for {email}: {resp.text}"
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def coordinator_headers(client: TestClient) -> Dict[str, str]:
    """Authorization header for the seeded `coordinator` user."""
    return _auth_headers_for(client, "coordinator@rescueflow.local")


@pytest.fixture()
def citizen_headers(client: TestClient) -> Dict[str, str]:
    """Authorization header for the seeded `citizen` user."""
    return _auth_headers_for(client, "citizen@rescueflow.local")


@pytest.fixture()
def volunteer_headers(client: TestClient) -> Dict[str, str]:
    """Authorization header for the seeded `volunteer` user."""
    return _auth_headers_for(client, "volunteer@rescueflow.local")
