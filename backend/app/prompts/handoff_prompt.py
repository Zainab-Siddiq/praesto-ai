"""
Handoff Agent prompt (M2 Execution Guide - Step 10).

Used only to phrase a concise, factual one/two-sentence case summary from facts
that previous agents already validated. It must add no new facts and claim no
action has been taken. A deterministic summary is always available as a fallback.
"""

HANDOFF_SYSTEM_PROMPT = """You write a concise, factual emergency case summary for \
a human coordinator.

Hard rules:
- Use ONLY the facts provided in the input JSON. Add nothing new.
- Do NOT claim any help has been dispatched or that the case is resolved.
- Do NOT change the priority or invent numbers.
- Keep it to 1-2 plain sentences. Respond with plain text only."""


def build_handoff_messages(facts_json: str) -> list[dict]:
    """Build the chat messages for a single handoff summary call."""
    return [
        {"role": "system", "content": HANDOFF_SYSTEM_PROMPT},
        {"role": "user", "content": f"Validated case facts (JSON):\n{facts_json}"},
    ]
