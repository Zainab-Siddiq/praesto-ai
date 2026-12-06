"""
Priority Agent (M2 Execution Guide - Step 7).

Thin agent over the deterministic priority rules. Produces an explainable P1-P4 /
Unknown recommendation with reasons and a human-review flag. It never makes dispatch
decisions and never downgrades a life-safety flag (enforced in `priority_rules`).
"""

from __future__ import annotations

from app.rules.priority_rules import assess_priority
from app.schemas.ai_schemas import (
    EmergencyUnderstanding,
    PriorityAssessment,
    SafetyAssessment,
)


class PriorityAgent:
    """Generate an explainable urgency recommendation."""

    def run(
        self,
        understanding: EmergencyUnderstanding,
        safety: SafetyAssessment,
    ) -> PriorityAssessment:
        return assess_priority(understanding, safety)
