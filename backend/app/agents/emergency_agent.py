"""
Emergency Understanding Agent (M2 Execution Guide - Step 5).

Converts a natural-language emergency report into structured, validated facts.

Design: DETERMINISTIC-FIRST, LLM-ENHANCED.
- A pure-Python deterministic extractor always runs. It never needs Groq, so the
  backend and the golden tests work offline and the result is reproducible.
- If Groq is configured AND available, an LLM pass enriches ONLY fields the
  deterministic pass left empty (and unions risk indicators). The LLM can never
  remove a deterministic risk indicator or override safety/priority rules.
"""

from __future__ import annotations

import logging
import re
from typing import List, Optional

from pydantic import BaseModel, Field

from app.prompts.understanding_prompt import build_understanding_messages
from app.schemas.ai_schemas import EmergencyUnderstanding
from app.services.groq_service import (
    GroqResponseError,
    GroqService,
    GroqUnavailableError,
)

logger = logging.getLogger("rescueflow.ai.understanding")

# Category keywords in precedence order (first match wins).
CATEGORY_KEYWORDS: List[tuple[str, tuple[str, ...]]] = [
    ("fire", ("fire", "burning", "flames", "flame", "smoke")),
    ("flood", ("flood", "flooding", "submerged", "water rising", "drowning", "drown")),
    ("natural_disaster", ("earthquake", "landslide", "storm", "hurricane", "cyclone", "tornado", "tsunami")),
    ("accident", ("accident", "crash", "collision", "car hit", "road accident")),
    ("missing_person", ("missing", "went missing", "cannot find", "can't find", "cant find", "disappeared")),
    (
        "medical",
        (
            "injured", "injury", "bleeding", "blood", "unconscious", "breathing",
            "heart attack", "chest pain", "fell", "fall", "fracture", "broken bone",
            "wound", "seizure", "choking", "allergic", "faint", "collapsed person",
        ),
    ),
]

_WORD_NUMBERS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
}

_SEVERE_BLEEDING_TERMS = ("severe", "heavy", "lot of blood", "won't stop", "wont stop", "gushing", "profuse")


class _LLMUnderstanding(BaseModel):
    """Shape of the JSON the Understanding prompt asks the model to return."""

    category: Optional[str] = None
    incident_type: Optional[str] = None
    people_affected: Optional[int] = Field(default=None, ge=0)
    people_trapped: Optional[bool] = None
    injuries: List[str] = Field(default_factory=list)
    consciousness: Optional[str] = None
    bleeding: Optional[bool] = None
    location_text: Optional[str] = None
    risk_indicators: List[str] = Field(default_factory=list)


def _extract_people_affected(text: str) -> Optional[int]:
    """Extract an explicit count from number words or digits; never guess."""
    for word, value in _WORD_NUMBERS.items():
        if re.search(rf"\b{word}\b", text):
            return value
    digit = re.search(r"\b(\d{1,4})\b", text)
    if digit:
        return int(digit.group(1))
    return None


def _deterministic_understanding(message: str) -> EmergencyUnderstanding:
    """Pure keyword/number extraction. Reproducible and offline-safe."""
    text = message.lower()

    # Category (first keyword group that matches)
    category: Optional[str] = None
    for name, keywords in CATEGORY_KEYWORDS:
        if any(kw in text for kw in keywords):
            category = name
            break

    risk: List[str] = []
    if any(kw in text for kw in ("fire", "burning", "flames", "flame", "smoke")):
        risk.append("active_fire")
    if "trapped" in text:
        risk.append("people_trapped")
    if any(kw in text for kw in ("unconscious", "passed out", "not responding", "unresponsive")):
        risk.append("unconscious")
    if any(kw in text for kw in ("not breathing", "cant breathe", "can't breathe", "cannot breathe")):
        risk.append("not_breathing")
    bleeding_present = ("bleeding" in text) or ("blood" in text)
    if bleeding_present and any(term in text for term in _SEVERE_BLEEDING_TERMS):
        risk.append("severe_bleeding")
    if any(kw in text for kw in ("drowning", "drown")):
        risk.append("drowning")
    if any(kw in text for kw in ("collapsed building", "building collapsed", "structure collapsed", "roof collapsed")):
        risk.append("structural_collapse")
    if any(kw in text for kw in ("fracture", "broken bone", "broken leg", "broken arm")):
        risk.append("fracture")
    if "chest pain" in text:
        risk.append("chest_pain")
    if category == "accident" and (bleeding_present or "injured" in text or "injury" in text):
        risk.append("accident_injury")
    if category == "flood":
        risk.append("flood_impact")

    # de-dup, preserve order
    risk = list(dict.fromkeys(risk))

    injuries: List[str] = []
    if bleeding_present:
        injuries.append("bleeding")
    if "head" in text and bleeding_present:
        injuries.append("head injury")
    if any(kw in text for kw in ("fracture", "broken bone", "broken leg", "broken arm")):
        injuries.append("fracture")
    injuries = list(dict.fromkeys(injuries))

    consciousness: Optional[str] = None
    if "unconscious" in risk or "unconscious" in text or "passed out" in text:
        consciousness = "unconscious"
    elif "conscious" in text:
        consciousness = "conscious"

    bleeding: Optional[bool] = True if bleeding_present else None
    people_trapped: Optional[bool] = True if "people_trapped" in risk else None
    people_affected = _extract_people_affected(text)

    missing: List[str] = []
    if category is None:
        missing.extend(["emergency_category", "severity_details"])

    return EmergencyUnderstanding(
        original_message=message,
        category=category,
        incident_type=None,
        description=message.strip(),
        people_affected=people_affected,
        people_trapped=people_trapped,
        injuries=injuries,
        consciousness=consciousness,
        bleeding=bleeding,
        location_text=None,
        risk_indicators=risk,
        missing_information=missing,
    )


def _merge(base: EmergencyUnderstanding, llm: _LLMUnderstanding) -> EmergencyUnderstanding:
    """
    Fill deterministic gaps with LLM output WITHOUT weakening safety signals.
    Deterministic risk indicators and known facts take precedence.
    """
    merged = base.model_copy(deep=True)

    if merged.category is None and llm.category:
        merged.category = llm.category
    if merged.incident_type is None and llm.incident_type:
        merged.incident_type = llm.incident_type
    if merged.people_affected is None and llm.people_affected is not None:
        merged.people_affected = llm.people_affected
    if merged.people_trapped is None and llm.people_trapped is not None:
        merged.people_trapped = llm.people_trapped
    if merged.consciousness is None and llm.consciousness:
        merged.consciousness = llm.consciousness
    if merged.bleeding is None and llm.bleeding is not None:
        merged.bleeding = llm.bleeding
    if merged.location_text is None and llm.location_text:
        merged.location_text = llm.location_text

    # Union injuries and risk indicators (never drop a deterministic one).
    merged.injuries = list(dict.fromkeys([*merged.injuries, *llm.injuries]))
    merged.risk_indicators = list(dict.fromkeys([*merged.risk_indicators, *llm.risk_indicators]))

    # Recompute category-related missing info after possible enrichment.
    if merged.category is not None:
        merged.missing_information = [
            m for m in merged.missing_information if m not in ("emergency_category", "severity_details")
        ]
    if merged.people_trapped is True and "people_trapped" not in merged.risk_indicators:
        merged.risk_indicators.append("people_trapped")

    return merged


class UnderstandingAgent:
    """Extracts validated emergency facts from a raw message."""

    def __init__(self, groq: Optional[GroqService] = None) -> None:
        self.groq = groq or GroqService()

    def run(self, message: str) -> EmergencyUnderstanding:
        base = _deterministic_understanding(message)

        if not self.groq.is_available():
            return base

        try:
            llm = self.groq.generate_structured(
                build_understanding_messages(message), _LLMUnderstanding
            )
        except (GroqUnavailableError, GroqResponseError) as exc:
            # Never fabricate; fall back to the deterministic result.
            logger.warning("Understanding LLM pass failed, using deterministic result: %s", exc)
            return base

        return _merge(base, llm)
