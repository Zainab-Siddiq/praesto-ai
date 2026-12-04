"""
Facility Reference Endpoint (Phase 2 - Step 8).

Endpoint:
- GET /api/facilities/nearby
"""

from typing import List, Optional

from fastapi import APIRouter, Query

from app.schemas.relief import FacilityOut
from app.services.facilities import get_nearby_facilities

router = APIRouter(prefix="/api/facilities", tags=["Facilities (Citizen)"])


@router.get("/nearby", response_model=List[FacilityOut])
def list_nearby_facilities(
    lat: Optional[float] = Query(default=None, ge=-90.0, le=90.0),
    lng: Optional[float] = Query(default=None, ge=-180.0, le=180.0),
    limit: int = Query(default=10, ge=1, le=50),
) -> List[FacilityOut]:
    """
    Return static verified reference facilities from seed data,
    optionally sorted by distance from `(lat, lng)`.
    """
    return get_nearby_facilities(lat=lat, lng=lng, limit=limit)
