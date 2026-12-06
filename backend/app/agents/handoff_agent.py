"""
Handoff Agent (M2 Execution Guide - Step 10).

Aggregates validated agent outputs into one concise, factual emergency report for
M3 / M4 display. It adds no new facts, never changes the priority, and never claims
any help has been dispatched. The human-readable summary uses Groq when available
but always has a deterministic fallback.
"""

from __future__ import annotations

import json
import logging
from typing import Optional

from app.agents.handoff_prompt_helpers import deterministic_summary
from app.prompts.handoff_prompt import build_handoff_messages
from app.schemas.ai_schemas import (
    EmergencyUnderstanding,
    HandoffSummary,
    PriorityAssessment,
    ResourceRecommendation,
    SafetyAssessment,
    VolunteerRecommendation,
)
from app.services.groq_service import (
    GroqResponseError,
    GroqService,
    GroqUnavailableError,
)

logger = logging.getLogger("rescueflow.ai.handoff")


class HandoffAgent:
    """Produce a validated, factual handoff summary."""

    def __init__(self, groq: Optional[GroqService] = None) -> None:
        self.groq = groq or GroqService()

    def run(
        self,
        understanding: EmergencyUnderstanding,
        safety: SafetyAssessment,
        priority: PriorityAssessment,
        resources: Optional[ResourceRecommendation] = None,
        volunteers: Optional[VolunteerRecommendation] = None,
    ) -> HandoffSummary:
        required_resources = (
            [r.resource for r in resources.requirements] if resources else []
        )
        recommended_volunteers = (
            [v.volunteer_id for v in volunteers.recommended] if volunteers else []
        )

        recommended_action = (
            "Immediate coordinator review and emergency-service guidance"
            if safety.immediate_guidance_required
            else "Coordinator review recommended"
        )

        summary_text = deterministic_summary(understanding, priority)

        # Optional LLM polish of the one-line summary (facts already fixed).
        if self.groq.is_available():
            facts_json = json.dumps(
                {
                    "category": understanding.category,
                    "priority": priority.priority.value,
                    "people_affected": understanding.people_affected,
                    "risk_indicators": understanding.risk_indicators,
                    "missing_information": understanding.missing_information,
                },
                ensure_ascii=False,
            )
            try:
                polished = self.groq.generate(build_handoff_messages(facts_json))
                if polished and polished.strip():
                    summary_text = polished.strip()
            except (GroqUnavailableError, GroqResponseError) as exc:
                logger.warning("Handoff LLM polish failed, using deterministic summary: %s", exc)

        return HandoffSummary(
            case_summary=summary_text,
            category=understanding.category,
            priority=priority.priority,
            people_affected=understanding.people_affected,
            risk_indicators=understanding.risk_indicators,
            required_resources=required_resources,
            recommended_volunteers=recommended_volunteers,
            missing_information=understanding.missing_information,
            recommended_action=recommended_action,
            requires_human_approval=True,
        )
