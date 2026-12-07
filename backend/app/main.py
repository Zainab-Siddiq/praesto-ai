"""
FastAPI Application Entrypoint (Phase 2 - Step 5).

Configures:
- FastAPI app metadata
- CORS middleware (restricted to `settings.cors_origins`, never `*` in prod)
- `GET /health` healthcheck endpoint
- All API routers (auth, emergency, coordinator/relief, facilities)
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.auth import router as auth_router
from app.api.coordinator import router as coordinator_router
from app.api.emergency import router as emergency_router
from app.api.facilities import router as facilities_router
from app.api.volunteer import router as volunteer_router
from app.config import settings

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "RescueFlow AI Backend & Data Layer (M1): deterministic emergency case "
        "persistence, consent-gated sharing, coordinator approvals, inventory math, "
        "and case audit timelines."
    ),
)

# Restrict CORS to configured frontend origin(s) from `.env` (FRONTEND_URL)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", tags=["Health"])
def health() -> dict:
    """Simple liveness probe for local checks and Render deployment."""
    return {"status": "ok"}


# Register domain routers
app.include_router(auth_router)
app.include_router(emergency_router)
app.include_router(coordinator_router)
app.include_router(facilities_router)
app.include_router(volunteer_router)
