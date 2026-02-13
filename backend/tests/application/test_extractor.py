from typing import cast

import pytest

from resume_parser.application.extractor import ResumeExtractor
from resume_parser.domain.exceptions import ExtractorConfigurationError
from resume_parser.domain.interfaces import FieldExtractor


class StubExtractor(FieldExtractor[object]):
    """Configurable test extractor for coordinator tests."""

    def __init__(self, value: object | None = None, raises: Exception | None = None) -> None:
        """Store return behavior for test calls."""
        self._value = value
        self._raises = raises
        self.calls: list[str] = []

    def extract(self, text: str) -> object:
        """Return configured value or raise configured exception."""
        self.calls.append(text)
        if self._raises is not None:
            raise self._raises
        return self._value


def test_init_raises_when_required_extractors_missing() -> None:
    """Reject coordinator construction if required fields are missing."""
    with pytest.raises(ExtractorConfigurationError, match="Missing field extractors"):
        ResumeExtractor({"name": StubExtractor("John Doe")})


def test_init_allows_extra_extractors() -> None:
    """Allow additional field extractors beyond assignment-required fields."""
    extractor = ResumeExtractor(
        {
            "name": StubExtractor("John Doe"),
            "email": StubExtractor("john@example.com"),
            "skills": StubExtractor(["Python"]),
            "summary": StubExtractor("Strong engineer"),
        }
    )
    assert set(extractor.get_available_fields()) == {"name", "email", "skills", "summary"}


def test_extract_all_returns_empty_resume_data_for_empty_text() -> None:
    """Return empty structured output when text input is empty."""
    extractor = ResumeExtractor(
        {
            "name": StubExtractor("John Doe"),
            "email": StubExtractor("john@example.com"),
            "skills": StubExtractor(["Python"]),
        }
    )
    result = extractor.extract_all("   ")
    assert result.name == ""
    assert result.email == ""
    assert result.skills == []


def test_extract_all_calls_required_extractors_and_normalizes_values() -> None:
    """Run required extractors and normalize their outputs."""
    name = StubExtractor("  John Doe  ")
    email = StubExtractor(" john@example.com ")
    skills = StubExtractor([" Python ", "", "Docker"])
    extra = StubExtractor("should not be used")

    extractor = ResumeExtractor(
        {
            "name": name,
            "email": email,
            "skills": skills,
            "extra": extra,
        }
    )
    result = extractor.extract_all("resume text")

    assert result.name == "John Doe"
    assert result.email == "john@example.com"
    assert result.skills == ["Python", "Docker"]
    assert name.calls == ["resume text"]
    assert email.calls == ["resume text"]
    assert skills.calls == ["resume text"]
    assert extra.calls == []


def test_extract_all_handles_extractor_exception_gracefully() -> None:
    """Continue and return partial output when one extractor fails."""
    extractor = ResumeExtractor(
        {
            "name": StubExtractor(raises=RuntimeError("boom")),
            "email": StubExtractor("john@example.com"),
            "skills": StubExtractor(["Python"]),
        }
    )
    result = extractor.extract_all("resume text")
    assert result.name == ""
    assert result.email == "john@example.com"
    assert result.skills == ["Python"]


def test_extract_all_handles_skills_extractor_exception_as_empty_list() -> None:
    """Return empty skills when skills extractor raises."""
    extractor = ResumeExtractor(
        {
            "name": StubExtractor("John Doe"),
            "email": StubExtractor("john@example.com"),
            "skills": StubExtractor(raises=RuntimeError("boom")),
        }
    )
    result = extractor.extract_all("resume text")
    assert result.name == "John Doe"
    assert result.email == "john@example.com"
    assert result.skills == []


def test_extract_all_defaults_skills_to_empty_list_when_non_sequence() -> None:
    """Return empty skills list when skills extractor gives invalid type."""
    extractor = ResumeExtractor(
        {
            "name": StubExtractor("John Doe"),
            "email": StubExtractor("john@example.com"),
            "skills": StubExtractor(123),
        }
    )
    result = extractor.extract_all("resume text")
    assert result.skills == []


def test_extract_all_defaults_skills_when_normalizer_returns_invalid_type(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Protect against unexpected non-list result after skills normalization."""
    extractor = ResumeExtractor(
        {
            "name": StubExtractor("John Doe"),
            "email": StubExtractor("john@example.com"),
            "skills": StubExtractor(["Python"]),
        }
    )

    def broken_normalize(_value: object | None) -> list[str]:
        return cast(list[str], "not-a-list")

    monkeypatch.setattr(extractor, "_normalize_skills", broken_normalize)

    result = extractor.extract_all("resume text")
    assert result.skills == []


def test_extract_all_sets_empty_email_when_normalized_value_is_blank() -> None:
    """Normalize blank email output to empty string."""
    extractor = ResumeExtractor(
        {
            "name": StubExtractor("John Doe"),
            "email": StubExtractor("   "),
            "skills": StubExtractor(["Python"]),
        }
    )
    result = extractor.extract_all("resume text")
    assert result.email == ""


def test_extract_field_raises_for_unknown_field() -> None:
    """Raise clear error for unknown field names."""
    extractor = ResumeExtractor(
        {
            "name": StubExtractor("John Doe"),
            "email": StubExtractor("john@example.com"),
            "skills": StubExtractor(["Python"]),
        }
    )
    with pytest.raises(ValueError, match="Unknown field"):
        extractor.extract_field("resume text", "summary")


def test_extract_field_returns_none_for_empty_text() -> None:
    """Return None when a single-field extraction gets empty text."""
    extractor = ResumeExtractor(
        {
            "name": StubExtractor("John Doe"),
            "email": StubExtractor("john@example.com"),
            "skills": StubExtractor(["Python"]),
        }
    )
    assert extractor.extract_field("   ", "name") is None


def test_extract_field_returns_extractor_value() -> None:
    """Return single-field extractor value when configured and valid."""
    extractor = ResumeExtractor(
        {
            "name": StubExtractor("John Doe"),
            "email": StubExtractor("john@example.com"),
            "skills": StubExtractor(["Python"]),
        }
    )
    assert extractor.extract_field("resume text", "name") == "John Doe"
