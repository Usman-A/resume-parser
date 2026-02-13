"""Skills FieldExtractor implementation using Gemini via LangChain."""

import os
from collections.abc import Iterable
from typing import Protocol, cast

from pydantic import BaseModel, Field

from resume_parser.domain.interfaces import FieldExtractor
from resume_parser.utils.logging import get_logger


## added classes for strict typing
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

    def __init__(self, model: str = "gemini-1.5-flash") -> None:
        """Initialize model config and key lookup."""
        self._logger = get_logger(__name__)
        self._model = model
        self._api_key = os.getenv("GEMINI_API_KEY")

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

        prompt = (
            "Extract technical and professional skills from this resume. "
            "Return only the `skills` list.\n\n"
            f"Resume text:\n{text}"
        )

        try:
            from langchain_google_genai import ChatGoogleGenerativeAI

            llm = cast(
                StructuredModel,
                ChatGoogleGenerativeAI(
                    model=self._model,
                    google_api_key=self._api_key,
                    temperature=0,
                ),
            )
            structured_llm = llm.with_structured_output(SkillsResponse)
            result = structured_llm.invoke(prompt)
            if isinstance(result, SkillsResponse):
                return self._normalize_to_set(result.skills)
            if isinstance(result, dict):
                raw = cast(object, result.get("skills", []))
                if isinstance(raw, list):
                    return self._normalize_to_set(raw)
            return set()
        except Exception as exc:
            self._logger.exception(f"Gemini skills extraction failed: {exc}")
            return set()

    def _normalize_to_set(self, skills: Iterable[str]) -> set[str]:
        normalized_skills: set[str] = set()
        for skill in skills:
            normalized = " ".join(skill.split()).strip()
            if normalized:
                normalized_skills.add(normalized)
        return normalized_skills
