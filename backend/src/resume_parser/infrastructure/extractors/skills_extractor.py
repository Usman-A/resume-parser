"""Skills FieldExtractor implementation using Gemini via LangChain."""

import os
import time
from collections.abc import Iterable
from typing import Protocol, cast

from pydantic import BaseModel, Field

from resume_parser.domain.interfaces import FieldExtractor
from resume_parser.utils.logging import get_logger


class SkillsResponse(BaseModel):
    """Structured Gemini response schema."""

    skills: set[str] = Field(default_factory=set)


class StructuredInvoker(Protocol):
    """Structured call wrapper returned by the chat model."""

    def invoke(self, prompt: str) -> object:
        """Invoke model call for a prompt."""


class StructuredModel(Protocol):
    """Protocol for models that support structured output."""

    def with_structured_output(self, schema: type[SkillsResponse]) -> StructuredInvoker:
        """Return structured output invoker for the given schema."""


class SkillsExtractor(FieldExtractor[list[str]]):
    """Extract skills with Gemini structured output."""

    _cooldown_until = 0.0

    def __init__(self, model: str | None = None) -> None:
        """Initialize model config and key lookup."""
        self._logger = get_logger(__name__)
        self._model = model or os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
        self._api_key = os.getenv("GEMINI_API_KEY")
        self._max_input_chars = int(os.getenv("GEMINI_MAX_INPUT_CHARS", "4000"))
        self._cooldown_seconds = int(os.getenv("GEMINI_COOLDOWN_SECONDS_ON_429", "120"))

    def extract(self, text: str) -> list[str]:
        """Return a skill set (no duplicates will be in the list)."""
        if not text.strip():
            self._logger.warning("Skills extraction received empty text")
            return []

        llm_skills = self._extract_with_llm(text)
        return list(llm_skills) if llm_skills else []

    def _extract_with_llm(self, text: str) -> set[str]:
        if not self._api_key:
            self._logger.warning("GEMINI_API_KEY is missing; skipping LLM skills extraction")
            return set()
        cooldown_remaining = self._cooldown_remaining_seconds()
        if cooldown_remaining > 0:
            self._logger.warning(
                f"Skipping Gemini call due to cooldown ({cooldown_remaining}s remaining)"
            )
            return set()

        prompt_text = self._truncate_text(text)

        prompt = (
            "Extract technical and professional skills from this resume. "
            "Return only the `skills` list.\n\n"
            f"Resume text:\n{prompt_text}"
        )

        try:
            from langchain_google_genai import ChatGoogleGenerativeAI

            self._logger.debug(f"Skills extraction using Gemini model: {self._model}")
            llm = cast(
                StructuredModel,
                ChatGoogleGenerativeAI(
                    model=self._model,
                    google_api_key=self._api_key,
                    temperature=0,
                    max_retries=1,
                ),
            )
            structured_llm = llm.with_structured_output(SkillsResponse)
            result = structured_llm.invoke(prompt)
            if isinstance(result, SkillsResponse):
                self._logger.debug("Skills extraction returned SkillsResponse payload")
                return self._normalize_to_set(result.skills)
            if isinstance(result, dict):
                self._logger.debug("Skills extraction returned dict payload")
                raw = cast(object, result.get("skills", []))
                if isinstance(raw, list):
                    return self._normalize_to_set(raw)
            self._logger.debug(
                "Skills extraction returned unsupported payload; defaulting to empty"
            )
            return set()
        except Exception as exc:
            message = str(exc)
            lowered = message.lower()
            if "NOT_FOUND" in message or "is not found" in message:
                self._logger.warning(
                    f"Gemini model '{self._model}' is unavailable; "
                    "set GEMINI_MODEL to a valid model"
                )
                return set()
            if (
                "RESOURCE_EXHAUSTED" in message
                or "quota" in lowered
                or "too many requests" in lowered
            ):
                self._set_cooldown()
                self._logger.warning(
                    "Gemini quota/rate limit hit; "
                    f"cooling down skills extraction for {self._cooldown_seconds}s"
                )
                return set()
            self._logger.error(
                f"Gemini skills extraction failed ({exc.__class__.__name__})"
            )
            return set()

    def _normalize_to_set(self, skills: Iterable[str]) -> set[str]:
        normalized_skills: set[str] = set()
        for skill in skills:
            normalized = " ".join(skill.split()).strip()
            if normalized:
                normalized_skills.add(normalized)
        return normalized_skills

    def _truncate_text(self, text: str) -> str:
        """Limit prompt size to reduce free-tier token pressure."""
        stripped = text.strip()
        if len(stripped) <= self._max_input_chars:
            return stripped
        self._logger.debug(
            f"Truncating resume text for skills extraction: {len(stripped)} -> "
            f"{self._max_input_chars} chars"
        )
        return stripped[: self._max_input_chars]

    def _cooldown_remaining_seconds(self) -> int:
        """Return remaining cooldown seconds before next Gemini call."""
        now = time.monotonic()
        remaining = int(self._cooldown_until - now)
        return remaining if remaining > 0 else 0

    def _set_cooldown(self) -> None:
        """Set shared cooldown window after quota/rate-limit errors."""
        next_allowed = time.monotonic() + self._cooldown_seconds
        self._cooldown_until = max(self._cooldown_until, next_allowed)
