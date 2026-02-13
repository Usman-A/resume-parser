"""Name implementation of FieldExtractor using spaCy NER."""

import re
from collections.abc import Iterable
from typing import Protocol, cast

from resume_parser.domain.interfaces import FieldExtractor
from resume_parser.utils.logging import get_logger


class SpacyEntity(Protocol):
    """Minimal entity interface used from spaCy output."""

    label_: str
    text: str


class SpacyDoc(Protocol):
    """Minimal doc interface used from spaCy output."""

    ents: Iterable[SpacyEntity]


class SpacyModel(Protocol):
    """Minimal callable spaCy model interface."""

    def __call__(self, text: str) -> SpacyDoc:
        """Run inference and return a doc with entities."""


class NameExtractor(FieldExtractor[str]):
    """Extract candidate name from the top section of resume text."""

    _NOISE_TOKENS = ("resume", "curriculum vitae", "cv")
    _HEADING_TERMS = {
        "education",
        "experience",
        "github",
        "highlight",
        "highlights",
        "internship",
        "objective",
        "profile",
        "project",
        "projects",
        "qualification",
        "qualifications",
        "skill",
        "skills",
        "summary",
    }

    def __init__(self, model_name: str = "en_core_web_trf") -> None:
        """Configure model name and logger for extraction."""
        self._logger = get_logger(__name__)
        self._model_name = model_name
        self._nlp: SpacyModel | None = None

    def extract(self, text: str) -> str:
        """Return first PERSON entity found in top 25% of resume text."""
        if not text.strip():
            self._logger.warning("Name extraction received empty text")
            return ""

        sample = self._top_section(text)
        self._logger.debug(
            f"Name extraction scanning top section ({len(sample)} chars from {len(text)} total)"
        )
        if not sample:
            self._logger.warning("Name extraction top-section sample was empty")
            return ""

        name = self._extract_with_model(sample)
        if name:
            return name

        fallback = self._extract_with_heuristic(sample)
        if fallback:
            self._logger.debug("Name extracted using heuristic fallback")
            return fallback

        self._logger.warning("No name could be extracted from resume text")
        return ""

    def _extract_with_model(self, sample: str) -> str:
        """Run spaCy extraction and return best PERSON entity if available."""
        nlp = self._load_model()
        if nlp is None:
            return ""

        try:
            doc = nlp(sample)
            for entity in doc.ents:
                if entity.label_ == "PERSON":
                    name = " ".join(str(entity.text).split()).strip()
                    if name:
                        self._logger.debug("Name extracted using spaCy PERSON entity")
                        return name

            self._logger.debug("No PERSON entity found in top resume section")
            return ""
        except Exception as exc:
            self._logger.exception(f"Name extraction failed while running spaCy: {exc}")
            return ""

    def _load_model(self) -> SpacyModel | None:
        """Load the configured spaCy model once and cache it."""
        if self._nlp is not None:
            self._logger.debug("Using cached spaCy model for name extraction")
            return self._nlp

        try:
            import spacy

            self._logger.debug(f"Loading spaCy model for name extraction: {self._model_name}")
            self._nlp = cast(SpacyModel, spacy.load(self._model_name))
            return self._nlp
        except Exception as exc:
            self._logger.exception(
                f"Unable to load spaCy model '{self._model_name}' for name extraction: {exc}"
            )
            return None

    def _top_section(self, text: str) -> str:
        """Return top 25% of text characters for early-name detection."""
        if len(text) <= 512:
            return text.strip()

        lines = text.splitlines()
        first_line = lines[0] if lines else text
        cutoff = min(max(1, len(text) // 4, len(first_line)), 6000)
        return text[:cutoff].strip()

    def _extract_with_heuristic(self, sample: str) -> str:
        """Simple fallback: use the first plausible name-like line near the top."""
        for raw_line in sample.splitlines()[:6]:
            line = self._clean_candidate_line(raw_line)
            if not line:
                continue
            lowered = line.lower()
            if any(token in lowered for token in self._NOISE_TOKENS):
                continue
            if any(token in lowered for token in ("http", "www.", ".com", ".org", ".net", "/")):
                continue
            if "@" in line or "linkedin" in lowered:
                continue
            if lowered.startswith(("email", "phone", "tel")):
                continue

            words = re.findall(r"[A-Za-z][A-Za-z'-]*", line)
            if not 2 <= len(words) <= 4:
                continue
            if any(word.lower() in self._HEADING_TERMS for word in words):
                continue

            return " ".join(self._normalize_name_word(word) for word in words)
        return ""

    def _normalize_name_word(self, word: str) -> str:
        """Normalize name token casing while preserving apostrophes/hyphens."""
        parts = re.split(r"([-'])", word)
        return "".join(part.capitalize() if part not in {"-", "'"} else part for part in parts)

    def _clean_candidate_line(self, line: str) -> str:
        """Remove common non-name content from a candidate line."""
        # Normalize whitespace first so downstream checks see a stable shape.
        cleaned = " ".join(line.split()).strip()
        if not cleaned:
            return ""

        # Resume headers often append role/contact after separators.
        # Keep only the left-most segment, which is usually the name.
        for separator in (" | ", " - ", " — ", " – "):
            if separator in cleaned:
                cleaned = cleaned.split(separator, 1)[0].strip()

        # Drop a leading "Name:" label if present.
        cleaned = re.sub(r"(?i)^name\s*:\s*", "", cleaned)
        # Remove trailing contact label fragments (e.g., "phone: ...").
        cleaned = re.sub(r"(?i)\b(email|phone|tel)\b.*$", "", cleaned).strip()
        # Remove inline email addresses.
        cleaned = re.sub(r"(?i)\b[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}\b", "", cleaned).strip()
        # Remove URLs and portfolio links.
        cleaned = re.sub(r"https?://\S+|www\.\S+", "", cleaned).strip()
        # Remove phone-number-like sequences.
        cleaned = re.sub(r"\+?\d[\d\s().-]{6,}\d", "", cleaned).strip()
        # Remove bracket noise and trailing punctuation.
        cleaned = re.sub(r"[()]+", " ", cleaned).strip(" ,;|:-")

        # Final pass to collapse any gaps created by removals above.
        return " ".join(cleaned.split()).strip()
