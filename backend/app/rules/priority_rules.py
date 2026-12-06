"""
Priority Rules (M2 Execution Guide - Step 7).

Deterministic priority recommendation. An LLM can add nuance elsewhere, but it can
NEVER downgrade a priority that a life-safety safety flag has locked to P1.

Levels (frozen enum shared with M1/M4):
    P1 Critical | P2 High | P3 Moderate | P4 Low | Unknown
"""

from __future__ import annotations

from typing import List

from app.rules.safety_rules import forces_critical
from app.schemas.ai_schemas import (
    EmergencyUnderstanding,
    PriorityAssessment,
    SafetyAssessment,
)
from app.schemas.enums import PriorityLevel

# Serious (but not automatically life-threatening) indicators -> at least P2.
HIGH_INDICATORS = {
    "active_fire",     # fire reported without a trapped/collapse life-safety flag
    "fracture",
    "chest_pain",
    "accident_injury",
    "flood_impact",
}

# Words that signal an explicitly non-urgent request -> P4.
NON_URGENT_TERMS = ("minor", "non-urgent", "not urgent", "small", "mild", "slight")


def assess_priority(
    understanding: EmergencyUnderstanding,
    safety: SafetyAssessment,
) -> PriorityAssessment:
    """Produce an explainable priority recommendation from facts + safety flags."""
    reasons: List[str] = []

    # 1. Deterministic life-safety override: safety flags lock P1 and cannot be lowered.
    if forces_critical(safety):
        for flag in safety.flags:
            reasons.append(f"Safety flag: {flag}")
        return PriorityAssessment(
            priority=PriorityLevel.P1,
            reasons=reasons or ["Life-safety indicator reported"],
            requires_human_review=True,
        )

    text = f"{understanding.description} {understanding.original_message}".lower()
    indicators = set(understanding.risk_indicators)

    # 2. No category and no indicators -> genuinely insufficient information.
    if understanding.category is None and not indicators:
        return PriorityAssessment(
            priority=PriorityLevel.UNKNOWN,
            reasons=["Insufficient information to recommend a priority level"],
            requires_human_review=True,
        )

    # 3. Explicitly non-urgent language -> P4.
    if any(term in text for term in NON_URGENT_TERMS):
        return PriorityAssessment(
            priority=PriorityLevel.P4,
            reasons=["Reported as a non-urgent assistance request"],
            requires_human_review=True,
        )

    # 4. Serious indicators or an injury/affected-people signal -> P2.
    has_high_indicator = bool(indicators & HIGH_INDICATORS)
    has_injury = bool(understanding.injuries) or understanding.bleeding is True
    many_affected = isinstance(understanding.people_affected, int) and understanding.people_affected >= 1

    if has_high_indicator or has_injury:
        if has_high_indicator:
            reasons.append("Serious situation indicator reported")
        if has_injury:
            reasons.append("Injury reported")
        if many_affected:
            reasons.append(f"{understanding.people_affected} person(s) reported affected")
        return PriorityAssessment(
            priority=PriorityLevel.P2,
            reasons=reasons,
            requires_human_review=True,
        )

    # 5. A classified emergency with no urgent indicators -> P3 (assistance, no immediate threat).
    if understanding.category is not None:
        reasons.append(f"Classified as '{understanding.category}' with no immediate-threat indicators")
        if many_affected:
            reasons.append(f"{understanding.people_affected} person(s) reported affected")
        return PriorityAssessment(
            priority=PriorityLevel.P3,
            reasons=reasons,
            requires_human_review=True,
        )

    # 6. Fallback: indicators present but uncategorized -> P3 for human review.
    return PriorityAssessment(
        priority=PriorityLevel.P3,
        reasons=["Risk indicators present; coordinator review required"],
        requires_human_review=True,
    )
