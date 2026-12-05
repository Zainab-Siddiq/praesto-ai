"""
Resource Agent (M2 Execution Guide - Step 8).

Compares resource requirements against REAL backend inventory snapshots supplied by
M1 (never queried directly here) and calculates shortages. It never invents stock,
never modifies inventory, and marks every recommendation as requiring human approval.

Quantity rule (documented, deterministic):
    required = people_affected when a positive count is known, otherwise 1 unit.
This is an explicit demo assumption, not a universal needs model.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from app.schemas.ai_schemas import ResourceRecommendation, ResourceRequirement

# Preferred resource categories per emergency category, in priority order.
CATEGORY_RESOURCE_MAP: Dict[str, List[str]] = {
    "fire": ["fire", "medical", "shelter"],
    "medical": ["medical"],
    "flood": ["water", "food", "shelter"],
    "accident": ["medical"],
    "natural_disaster": ["shelter", "water", "food", "medical"],
    "missing_person": [],
    "other": [],
}

MAX_REQUIREMENTS = 3


def _required_quantity(people_affected: Optional[int]) -> int:
    if isinstance(people_affected, int) and people_affected > 0:
        return people_affected
    return 1


class ResourceAgent:
    """Identify resource needs and compare them with available inventory."""

    def run(
        self,
        category: Optional[str],
        people_affected: Optional[int],
        available_resources: List[Dict[str, Any]],
    ) -> ResourceRecommendation:
        resources = available_resources or []
        inventory_available = bool(resources)
        required_qty = _required_quantity(people_affected)

        requirements: List[ResourceRequirement] = []
        used_ids: set[int] = set()

        preferred = CATEGORY_RESOURCE_MAP.get((category or "").lower(), [])

        # 1. Match preferred categories against real inventory.
        for cat in preferred:
            for res in resources:
                rid = res.get("id")
                if rid in used_ids:
                    continue
                if (res.get("category") or "").lower() == cat and int(res.get("available_quantity", 0)) > 0:
                    available = int(res.get("available_quantity", 0))
                    requirements.append(
                        ResourceRequirement(
                            resource=res.get("name", cat),
                            category=res.get("category", cat),
                            resource_id=rid,
                            required=required_qty,
                            available=available,
                            shortage=max(0, required_qty - available),
                        )
                    )
                    used_ids.add(rid)
                    break
            if len(requirements) >= MAX_REQUIREMENTS:
                break

        # 2. Fallback: if nothing matched by category, recommend the first stocked resource.
        if not requirements:
            for res in resources:
                if int(res.get("available_quantity", 0)) > 0:
                    available = int(res.get("available_quantity", 0))
                    requirements.append(
                        ResourceRequirement(
                            resource=res.get("name", "resource"),
                            category=res.get("category", "general"),
                            resource_id=res.get("id"),
                            required=required_qty,
                            available=available,
                            shortage=max(0, required_qty - available),
                        )
                    )
                    break

        return ResourceRecommendation(
            requirements=requirements,
            inventory_available=inventory_available,
            requires_approval=True,
        )
