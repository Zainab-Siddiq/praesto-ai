"""
SQLAlchemy database engine and per-request session setup.

Provides:
- `engine`: Configured SQLAlchemy engine bound to `settings.DATABASE_URL`
- `SessionLocal`: Session factory for creating DB sessions
- `Base`: Declarative base class inherited by all 8 ORM models
- `get_db()`: FastAPI dependency yielding a session and closing it safely
- `init_db()`: Helper to create all tables in the target database
"""

from typing import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, declarative_base, sessionmaker

from app.config import settings

def _normalize_database_url(url: str) -> str:
    """
    Ensure SQLAlchemy uses the installed `psycopg2` driver when given a standard
    `postgresql://` or `postgres://` URL (SQLAlchemy 2.1 defaults to `psycopg` v3).
    """
    if url.startswith("postgres://"):
        return "postgresql+psycopg2://" + url[len("postgres://") :]
    if url.startswith("postgresql://"):
        return "postgresql+psycopg2://" + url[len("postgresql://") :]
    return url


DATABASE_URL = _normalize_database_url(settings.DATABASE_URL)

# SQLite requires `check_same_thread=False` when used across FastAPI threads (e.g. tests).
# PostgreSQL uses `pool_pre_ping=True` to gracefully recover from idle connection drops
# common in managed serverless Postgres (Supabase / Neon).
if DATABASE_URL.startswith("sqlite"):
    engine = create_engine(
        DATABASE_URL,
        connect_args={"check_same_thread": False},
    )
else:
    engine = create_engine(
        DATABASE_URL,
        pool_pre_ping=True,
    )

# Disable autocommit/autoflush so transactions remain explicit and deterministic.
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Single declarative Base shared by all SQLAlchemy models.
Base = declarative_base()


def get_db() -> Generator[Session, None, None]:
    """
    FastAPI dependency that opens a database session per request
    and guarantees it is closed when the request finishes.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """
    Import all ORM models so SQLAlchemy registers their tables on `Base.metadata`,
    then create any missing tables in the connected database.
    """
    # Importing models package registers all 8 tables with Base.metadata.
    import app.models  # noqa: F401

    Base.metadata.create_all(bind=engine)
