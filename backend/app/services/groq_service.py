"""
Groq Integration Service (M2 Execution Guide - Step 4).

A single reusable LLM client wrapper so agents do not each re-create a client.

Key behaviours:
- API key is read from the environment / M1's settings; never hardcoded.
- `groq` is imported lazily so the backend and test suite import cleanly even when
  the package is not installed or no key is configured.
- `is_available()` lets callers fall back to deterministic logic instead of failing.
- Failures raise controlled exceptions; they are NEVER silently replaced with
  fabricated emergency data.
- Limited retries for transient errors only (no infinite retry).
"""

from __future__ import annotations

import json
import logging
import os
import time
from typing import List, Optional, Type, TypeVar

from pydantic import BaseModel, ValidationError

from app.config import settings

logger = logging.getLogger("rescueflow.ai.groq")

T = TypeVar("T", bound=BaseModel)

DEFAULT_MODEL = "llama-3.3-70b-versatile"
MAX_RETRIES = 2            # total attempts = MAX_RETRIES + 1
RETRY_BACKOFF_SECONDS = 0.8
REQUEST_TIMEOUT_SECONDS = 30.0


class GroqUnavailableError(RuntimeError):
    """Raised when the Groq service cannot be used (no key, package missing, or API down)."""


class GroqResponseError(RuntimeError):
    """Raised when Groq returns a response that cannot be parsed/validated."""


def _resolve_api_key() -> str:
    """Prefer the environment variable, fall back to M1's settings object."""
    return os.getenv("GROQ_API_KEY") or getattr(settings, "GROQ_API_KEY", "") or ""


def _resolve_model() -> str:
    return os.getenv("GROQ_MODEL") or getattr(settings, "GROQ_MODEL", "") or DEFAULT_MODEL


class GroqService:
    """Reusable wrapper around the Groq chat-completions API."""

    def __init__(self) -> None:
        self.api_key = _resolve_api_key()
        self.model = _resolve_model()
        self._client = None  # created lazily on first use

    # ------------------------------------------------------------------ #
    # Availability
    # ------------------------------------------------------------------ #
    def is_available(self) -> bool:
        """True only when a key is configured AND the groq package can be imported."""
        if not self.api_key:
            return False
        try:
            import groq  # noqa: F401
        except ImportError:
            return False
        return True

    def _get_client(self):
        if self._client is not None:
            return self._client
        if not self.api_key:
            raise GroqUnavailableError("GROQ_API_KEY is not configured.")
        try:
            from groq import Groq
        except ImportError as exc:  # pragma: no cover - environment dependent
            raise GroqUnavailableError("The 'groq' package is not installed.") from exc
        self._client = Groq(api_key=self.api_key, timeout=REQUEST_TIMEOUT_SECONDS)
        return self._client

    # ------------------------------------------------------------------ #
    # Raw generation
    # ------------------------------------------------------------------ #
    def generate(self, messages: List[dict], *, json_mode: bool = False) -> str:
        """
        Send chat messages and return the raw text content.

        Retries only on transient errors, up to MAX_RETRIES extra attempts.
        Raises GroqUnavailableError on unrecoverable API/connection failure.
        """
        client = self._get_client()
        kwargs = {"model": self.model, "messages": messages, "temperature": 0.0}
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}

        last_error: Optional[Exception] = None
        for attempt in range(MAX_RETRIES + 1):
            try:
                response = client.chat.completions.create(**kwargs)
                content = response.choices[0].message.content
                if not content:
                    raise GroqResponseError("Groq returned an empty response.")
                return content
            except GroqResponseError:
                raise
            except Exception as exc:  # network/5xx/rate-limit -> limited retry
                last_error = exc
                if attempt < MAX_RETRIES:
                    time.sleep(RETRY_BACKOFF_SECONDS * (attempt + 1))
                    continue
        raise GroqUnavailableError(f"Groq request failed after retries: {last_error}")

    # ------------------------------------------------------------------ #
    # Structured (JSON) generation + validation
    # ------------------------------------------------------------------ #
    def generate_structured(self, messages: List[dict], schema: Type[T]) -> T:
        """
        Request JSON output and validate it against a Pydantic schema.

        Raises:
            GroqUnavailableError: the API could not be reached.
            GroqResponseError: the response was not valid JSON for `schema`.
        """
        raw = self.generate(messages, json_mode=True)
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise GroqResponseError(f"Groq returned invalid JSON: {exc}") from exc
        try:
            return schema.model_validate(data)
        except ValidationError as exc:
            raise GroqResponseError(f"Groq JSON failed schema validation: {exc}") from exc
