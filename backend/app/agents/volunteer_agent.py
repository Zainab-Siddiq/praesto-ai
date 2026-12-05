"""
Volunteer Agent (M2 Execution Guide - Step 9).

Recommends eligible volunteers from REAL backend records supplied by M1. It filters
out unavailable volunteers, matches skills to the incident, and requires coordinator
approval before any assignment. It never auto-assigns and never treats stale or
fictional availability as current.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from app.schemas.ai_schemas import VolunteerMatch, VolunteerRecommendation

# Preferred volunteer skills per emergency category.
CATEGORY_SKILL_MAP: Dict[str, List[str]] = {
    "fire": ["fire_safety", "search_rescue"],
    "medical": ["first_aid", "triage"],
    "flood": ["water_distribution", "logistics", "search_rescue"],
    "accident": ["first_aid", "triage", "search_rescue"],
    "natural_disaster": ["search_rescue", "logistics", "first_aid"],
    "missing_person": ["search_rescue"],
    "other": [],
}

MAX_RECOMMENDATIONS = 3


def _is_available(vol: Dict[str, Any]) -> bool:
    return bool(vol.get("availability")) and vol.get("status") == "available"


class VolunteerAgent:
    """Match available volunteers to an incident's required skills."""

    def run(
        self,
        category: Optional[str],
        available_volunteers: List[Dict[str, Any]],
        required_skills: Optional[List[str]] = None,
    ) -> VolunteerRecommendation:
        volunteers = [v for v in (available_volunteers or []) if _is_available(v)]
        preferred = required_skills or CATEGORY_SKILL_MAP.get((category or "").lower(), [])
        preferred_set = {s.lower() for s in preferred}

        scored: List[tuple[int, int, Dict[str, Any], List[str]]] = []
        for vol in volunteers:
            skills = [str(s).lower() for s in (vol.get("skills") or [])]
            matched = [s for s in skills if s in preferred_set]
            scored.append((len(matched), -int(vol.get("id", 0)), vol, matched))

        # Sort by overlap desc, then by id asc (id encoded as negative for stable sort).
        scored.sort(key=lambda t: (t[0], t[1]), reverse=True)

        with_match = [t for t in scored if t[0] > 0]
        chosen = with_match or scored  # if no skill match, still offer available volunteers

        recommended: List[VolunteerMatch] = []
        for overlap, _neg_id, vol, matched in chosen[:MAX_RECOMMENDATIONS]:
            if overlap > 0:
                reason = f"Relevant skills: {', '.join(matched)}"
            else:
                reason = "Available volunteer (no specialized skill match for this incident)"
            recommended.append(
                VolunteerMatch(
                    volunteer_id=int(vol["id"]),
                    name=vol.get("name"),
                    matched_skills=matched,
                    reason=reason,
                )
            )

        return VolunteerRecommendation(recommended=recommended, requires_human_approval=True)
