"""
Application configuration module.

Loads environment variables from `backend/.env` using pydantic-settings so that
secrets (like DATABASE_URL and AUTH_SECRET) are never hardcoded in source code.
"""

from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict

# Resolve the `backend/` directory regardless of where the command is run from.
BACKEND_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Typed application settings loaded from environment variables or `.env`."""

    APP_NAME: str = "RescueFlow AI API"
    APP_VERSION: str = "1.0.0"

    # PostgreSQL connection string (Supabase / Neon in shared/prod, local PostgreSQL in dev)
    DATABASE_URL: str = "postgresql://postgres:postgres@localhost:5432/rescueflow"

    # Comma-separated list of allowed frontend origins for CORS (M3 & M4 UIs).
    # Never use "*" in production deployments.
    FRONTEND_URL: str = "http://localhost:5173"

    # Signing secret for MVP bearer tokens (HMAC-SHA256).
    AUTH_SECRET: str = "local-dev-secret-change-in-production"

    # Token lifetime in minutes for MVP auth tokens (default: 24 hours).
    AUTH_TOKEN_EXPIRE_MINUTES: int = 1440

    # Placeholder for M2 AI integration (Phase 4+); unused by M1 deterministic endpoints.
    GROQ_API_KEY: str = ""

    model_config = SettingsConfigDict(
        env_file=str(BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins(self) -> List[str]:
        """
        Parse FRONTEND_URL (supports comma-separated origins) into a clean list.
        Strips trailing slashes because browser Origin headers never include them.
        """
        origins = [
            origin.strip().rstrip("/")
            for origin in self.FRONTEND_URL.split(",")
            if origin.strip()
        ]
        return origins or ["http://localhost:5173"]

    @property
    def seed_dir(self) -> Path:
        """Absolute path to `backend/data/seed` containing fictional seed JSON files."""
        return BACKEND_DIR / "data" / "seed"


# Singleton settings instance imported across the backend.
settings = Settings()
