"""Deterministic handoff summary builder (offline-safe fallback for the Handoff Agent)."""

from __future__ import annotations

from app.schemas.ai_schemas import EmergencyUnderstanding, PriorityAssessment


def deterministic_summary(
    understanding: EmergencyUnderstanding,
    priority: PriorityAssessment,
) -> str:
    """Build a concise factual summary from validated facts only (no LLM, no new facts)."""
    category = understanding.category or "unclassified"
    parts = [f"{category.replace('_', ' ').capitalize()} emergency reported"]

    if isinstance(understanding.people_affected, int):
        parts.append(f"{understanding.people_affected} person(s) affected")
    if understanding.people_trapped:
        parts.append("people reported trapped")
    if understanding.injuries:
        parts.append("injuries: " + ", ".join(understanding.injuries))

    summary = "; ".join(parts) + f". Recommended priority {priority.priority.value}."
    if understanding.missing_information:
        summary += " Missing: " + ", ".join(understanding.missing_information) + "."
    return summary
