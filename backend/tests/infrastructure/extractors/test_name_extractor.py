import sys
from types import SimpleNamespace
from typing import cast

import pytest

from resume_parser.infrastructure.extractors.name_extractor import NameExtractor, SpacyModel


class FakeEntity:
    """Fake spaCy entity object."""

    def __init__(self, label: str, text: str) -> None:
        """Store label and text values."""
        self.label_ = label
        self.text = text


class FakeDoc:
    """Fake spaCy doc object."""

    def __init__(self, entities: list[FakeEntity]) -> None:
        """Store fake entities."""
        self.ents = entities


class FakeModel:
    """Fake spaCy model callable."""

    def __init__(self, entities: list[FakeEntity]) -> None:
        """Store entities to return in fake docs."""
        self._entities = entities

    def __call__(self, _text: str) -> FakeDoc:
        """Return a fake document with configured entities."""
        return FakeDoc(self._entities)


def test_extract_returns_empty_for_empty_text() -> None:
    """Return empty string when resume text is empty."""
    extractor = NameExtractor()
    assert extractor.extract("   ") == ""


def test_extract_returns_empty_when_top_section_is_empty(monkeypatch: pytest.MonkeyPatch) -> None:
    """Return empty string when top-section sampling yields no content."""
    extractor = NameExtractor()
    monkeypatch.setattr(extractor, "_top_section", lambda _text: "")
    assert extractor.extract("John Doe\nSome text") == ""


def test_extract_returns_empty_when_model_is_unavailable(monkeypatch: pytest.MonkeyPatch) -> None:
    """Return empty string when model loader fails."""
    extractor = NameExtractor()
    monkeypatch.setattr(extractor, "_load_model", lambda: None)
    assert extractor.extract("John Doe\nSome text") == ""


def test_extract_returns_first_person_entity(monkeypatch: pytest.MonkeyPatch) -> None:
    """Return first PERSON entity found in top sample."""
    extractor = NameExtractor()
    fake_model = FakeModel([FakeEntity("ORG", "Acme"), FakeEntity("PERSON", "  John Doe  ")])
    monkeypatch.setattr(extractor, "_load_model", lambda: fake_model)
    assert extractor.extract("John Doe\nExperience section...") == "John Doe"


def test_extract_returns_first_person_entity_when_multiple_exist(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Return first PERSON entity when multiple are present."""
    extractor = NameExtractor()
    fake_model = FakeModel([FakeEntity("PERSON", "John"), FakeEntity("PERSON", "John William Doe")])
    monkeypatch.setattr(extractor, "_load_model", lambda: fake_model)
    assert extractor.extract("John William Doe\nExperience section...") == "John"


def test_extract_returns_empty_when_no_person_entity(monkeypatch: pytest.MonkeyPatch) -> None:
    """Return empty string when no PERSON entities exist."""
    extractor = NameExtractor()
    fake_model = FakeModel([FakeEntity("ORG", "Acme"), FakeEntity("GPE", "Boston")])
    monkeypatch.setattr(extractor, "_load_model", lambda: fake_model)
    assert extractor.extract("Candidate text") == ""


def test_extract_returns_empty_when_model_inference_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    """Return empty string when model call raises unexpectedly."""
    extractor = NameExtractor()

    def broken_model(_text: str) -> FakeDoc:
        raise RuntimeError("boom")

    monkeypatch.setattr(extractor, "_load_model", lambda: broken_model)
    assert extractor.extract("Candidate text") == ""


def test_load_model_returns_cached_model_when_present() -> None:
    """Return cached model without importing spaCy."""
    extractor = NameExtractor()
    fake_model = FakeModel([FakeEntity("PERSON", "John Doe")])
    extractor._nlp = cast(SpacyModel, fake_model)
    assert extractor._load_model() is extractor._nlp


def test_load_model_returns_none_when_spacy_load_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    """Return None if spaCy load raises an exception."""

    def broken_load(_model_name: str) -> FakeModel:
        raise RuntimeError("cannot load")

    extractor = NameExtractor()
    monkeypatch.setitem(sys.modules, "spacy", SimpleNamespace(load=broken_load))
    assert extractor._load_model() is None


def test_load_model_caches_loaded_spacy_model(monkeypatch: pytest.MonkeyPatch) -> None:
    """Load and cache model when spaCy succeeds."""
    fake_model = FakeModel([FakeEntity("PERSON", "Jane Doe")])
    extractor = NameExtractor()
    monkeypatch.setitem(sys.modules, "spacy", SimpleNamespace(load=lambda _name: fake_model))

    loaded = extractor._load_model()

    assert loaded is extractor._nlp
    assert extractor._nlp is not None


def test_top_section_returns_first_quarter_of_text() -> None:
    """Return top 25% slice of input text."""
    extractor = NameExtractor()
    assert extractor._top_section("abcdefghijkl") == "abc"
