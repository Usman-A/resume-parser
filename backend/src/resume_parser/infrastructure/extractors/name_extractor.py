"""Name implementation of FieldExtractor using spaCy NER."""

from collections.abc import Iterable
from typing import Protocol, cast

from resume_parser.domain.interfaces import FieldExtractor
from resume_parser.utils.logging import get_logger

# Added some types for strict typing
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
        if not sample:
            self._logger.warning("Name extraction top-section sample was empty")
            return ""

        return self._extract_with_model(sample)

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

            self._logger.warning("No PERSON entity found in top resume section")
            return ""
        except Exception as exc:
            self._logger.exception(f"Name extraction failed while running spaCy: {exc}")
            return ""

    def _load_model(self) -> SpacyModel | None:
        """Load the configured spaCy model once and cache it."""
        if self._nlp is not None:
            return self._nlp

        try:
            import spacy

            self._nlp = cast(SpacyModel, spacy.load(self._model_name))
            return self._nlp
        except Exception as exc:
            self._logger.exception(
                f"Unable to load spaCy model '{self._model_name}' for name extraction: {exc}"
            )
            return None

    def _top_section(self, text: str) -> str:
        """Return top 25% of text characters for early-name detection."""
        cutoff = min(max(1, len(text) // 4), 6000)
        return text[:cutoff].strip()
