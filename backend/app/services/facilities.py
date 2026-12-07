"""
Facilities Reference Service (Phase 2 - Step 8).

Loads clearly fictional/static verified facilities from `data/seed/facilities.json`
and optionally sorts them by Haversine distance when user coordinates are provided.
"""

import json
import math
from typing import List, Optional

from app.config import settings
from app.schemas.relief import FacilityOut


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Compute great-circle distance in kilometers between two lat/lng points."""
    earth_radius_km = 6371.0
    d_lat = math.radians(lat2 - lat1)
    d_lon = math.radians(lon2 - lon1)
    a = (
        math.sin(d_lat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(d_lon / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return round(earth_radius_km * c, 2)


def get_nearby_facilities(
    lat: Optional[float] = None,
    lng: Optional[float] = None,
    limit: int = 10,
) -> List[FacilityOut]:
    """
    Return verified facilities from static seed JSON.
    Does NOT claim live hospital/bed/ambulance availability.
    """
    facilities_path = settings.seed_dir / "facilities.json"
    if not facilities_path.exists():
        return []

    with facilities_path.open("r", encoding="utf-8") as f:
        raw_items = json.load(f)

    results: List[FacilityOut] = []
    for item in raw_items:
        # Only expose verified reference facilities (Step 8 rule)
        if not item.get("verified", True):
            continue

        distance_km: Optional[float] = None
        if lat is not None and lng is not None:
            distance_km = _haversine_km(lat, lng, item["latitude"], item["longitude"])

        results.append(
            FacilityOut(
                id=str(item["id"]),
                name=item["name"],
                type=item["type"],
                address=item["address"],
                latitude=item["latitude"],
                longitude=item["longitude"],
                phone=item.get("phone"),
                verified=True,
                distance_km=distance_km,
            )
        )

    # Sort closest first when coordinates were provided
    if lat is not None and lng is not None:
        results.sort(key=lambda fac: fac.distance_km if fac.distance_km is not None else float("inf"))

    return results[:limit]
