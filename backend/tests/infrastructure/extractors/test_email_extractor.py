import pytest

from resume_parser.infrastructure.extractors.email_extractor import EmailExtractor


def test_extract_returns_empty_string_for_empty_text() -> None:
    """Return empty string when resume text is empty."""
    extractor = EmailExtractor()
    assert extractor.extract("   ") == ""


def test_extract_reads_email_from_mailto_link() -> None:
    """Prefer mailto extraction when link exists."""
    extractor = EmailExtractor()
    text = 'Contact: <a href="mailto:user%40example.com?subject=hello">Email</a>'
    assert extractor.extract(text) == "user@example.com"


def test_extract_uses_regex_when_mailto_missing() -> None:
    """Use regex fallback when no mailto link exists."""
    extractor = EmailExtractor()
    text = "Reach me at first.person@example.org for details."
    assert extractor.extract(text) == "first.person@example.org"


def test_extract_returns_empty_string_when_no_email_found() -> None:
    """Return empty string when no email pattern is present."""
    extractor = EmailExtractor()
    assert extractor.extract("No contact info here.") == ""


def test_extract_returns_empty_when_mailto_value_is_not_email() -> None:
    """Ignore mailto values that do not include '@'."""
    extractor = EmailExtractor()
    text = 'See <a href="mailto:not-an-email?subject=hello">Email</a>'
    assert extractor.extract(text) == ""


def test_extract_handles_internal_exceptions(monkeypatch: pytest.MonkeyPatch) -> None:
    """Return empty string when extraction raises unexpectedly."""
    extractor = EmailExtractor()

    def raise_error(_text: str) -> str:
        raise RuntimeError("boom")

    monkeypatch.setattr(extractor, "_extract_from_mailto", raise_error)
    assert extractor.extract("user@example.com") == ""
