"""
Safety Rules Engine (M2 Execution Guide - Step 6).

Deterministic, reviewed high-risk detection. This engine runs WITHOUT any LLM so
that urgent guidance is always available even if Groq is unavailable, and so that
an LLM can never downgrade a genuine critical indicator.

IMPORTANT — this is an engineering skeleton, NOT a clinically validated triage
protocol. The guidance strings below are placeholders and must be reviewed against
authoritative emergency guidance by qualified reviewers before operational use.
Each entry carries a source/review placeholder for exactly that reason.
"""

from __future__ import annotations

from typing import Dict, List

from app.schemas.ai_schemas import EmergencyUnderstanding, SafetyAssessment

# Risk-indicator token -> (FLAG, reviewed guidance message).
# `review` marks that the text is a placeholder pending qualified review.
GUIDANCE_CATALOG: Dict[str, Dict[str, str]] = {
    "active_fire": {
        "flag": "ACTIVE_FIRE_REPORTED",
        "guidance": (
            "Get everyone out and stay out; do not use elevators. "
            "Call your local emergency number now."
        ),
        "source": "placeholder",
        "review": "pending_qualified_review",
    },
    "people_trapped": {
        "flag": "PEOPLE_TRAPPED_REPORTED",
        "guidance": (
            "Do not attempt a dangerous rescue yourself. "
            "Report the exact location and number of people trapped to emergency services."
        ),
        "source": "placeholder",
        "review": "pending_qualified_review",
    },
    "unconscious": {
        "flag": "UNCONSCIOUSNESS_REPORTED",
        "guidance": (
            "Call emergency services immediately and keep the person still. "
            "Follow the dispatcher's instructions."
        ),
        "source": "placeholder",
        "review": "pending_qualified_review",
    },
    "not_breathing": {
        "flag": "NOT_BREATHING_REPORTED",
        "guidance": (
            "Call emergency services immediately. "
            "Follow the dispatcher's CPR instructions if you are able."
        ),
        "source": "placeholder",
        "review": "pending_qualified_review",
    },
    "severe_bleeding": {
        "flag": "SEVERE_BLEEDING_REPORTED",
        "guidance": (
            "Call emergency services. Apply firm, direct pressure to the wound "
            "with a clean cloth until help arrives."
        ),
        "source": "placeholder",
        "review": "pending_qualified_review",
    },
    "drowning": {
        "flag": "DROWNING_REPORTED",
        "guidance": (
            "Call emergency services. Do not enter the water unless trained; "
            "try to reach or throw something that floats."
        ),
        "source": "placeholder",
        "review": "pending_qualified_review",
    },
    "structural_collapse": {
        "flag": "STRUCTURAL_COLLAPSE_REPORTED",
        "guidance": (
            "Move to a safe distance and call emergency services. "
            "Do not re-enter a damaged structure."
        ),
        "source": "placeholder",
        "review": "pending_qualified_review",
    },
}


def evaluate_safety(understanding: EmergencyUnderstanding) -> SafetyAssessment:
    """
    Map validated risk indicators to reviewed flags and guidance.

    Returns a SafetyAssessment. `immediate_guidance_required` is True whenever ANY
    predefined critical indicator is present. Absence of a flag is NEVER treated as
    proof that someone is safe.
    """
    flags: List[str] = []
    guidance: List[str] = []

    for indicator in understanding.risk_indicators:
        entry = GUIDANCE_CATALOG.get(indicator)
        if entry is None:
            continue
        if entry["flag"] not in flags:
            flags.append(entry["flag"])
            guidance.append(entry["guidance"])

    return SafetyAssessment(
        flags=flags,
        immediate_guidance_required=bool(flags),
        guidance=guidance,
    )


# Flags that always force a P1 (life-safety) recommendation.
# NOTE: an active fire alone shows urgent guidance (immediate_guidance_required) but is
# treated as P2 by the priority rules unless combined with a life-safety flag below
# (e.g. people trapped), which is the golden critical scenario.
LIFE_SAFETY_FLAGS = {
    "PEOPLE_TRAPPED_REPORTED",
    "UNCONSCIOUSNESS_REPORTED",
    "NOT_BREATHING_REPORTED",
    "SEVERE_BLEEDING_REPORTED",
    "DROWNING_REPORTED",
    "STRUCTURAL_COLLAPSE_REPORTED",
}


def forces_critical(safety: SafetyAssessment) -> bool:
    """True when a deterministic life-safety flag must lock priority to P1."""
    return any(flag in LIFE_SAFETY_FLAGS for flag in safety.flags)
