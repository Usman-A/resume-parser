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


def test_extract_skips_blacklisted_placeholder_email() -> None:
    """Skip known placeholder addresses and return next valid candidate."""
    extractor = EmailExtractor()
    text = "Contacts: example@example.com and real.user@example.com"
    assert extractor.extract(text) == "real.user@example.com"


def test_extract_normalizes_mailto_candidate_before_validation() -> None:
    """Normalize mailto candidates before returning extracted email."""
    extractor = EmailExtractor()
    text = 'Contact: <a href="mailto:USER%40EXAMPLE.COM;">Email</a>'
    assert extractor.extract(text) == "user@example.com"


def test_select_first_valid_email_skips_empty_candidate() -> None:
    """Skip candidates that normalize to empty values."""
    extractor = EmailExtractor()
    assert extractor._select_first_valid_email(["mailto:"]) == ""


def test_normalize_email_candidate_removes_mailto_prefix() -> None:
    """Normalize raw mailto candidate values."""
    extractor = EmailExtractor()
    assert extractor._normalize_email_candidate("mailto:USER@EXAMPLE.COM") == "user@example.com"


def test_is_valid_email_rejects_missing_at() -> None:
    """Reject malformed email that has no @."""
    extractor = EmailExtractor()
    assert extractor._is_valid_email("invalid.example.com") is False


def test_is_valid_email_rejects_missing_domain_dot() -> None:
    """Reject malformed email domain with no dot."""
    extractor = EmailExtractor()
    assert extractor._is_valid_email("user@examplecom") is False


def test_is_valid_email_rejects_whitespace() -> None:
    """Reject email strings containing whitespace."""
    extractor = EmailExtractor()
    assert extractor._is_valid_email("user @example.com") is False


def test_is_valid_email_rejects_too_short_values() -> None:
    """Reject values shorter than the minimum practical email length."""
    extractor = EmailExtractor()
    assert extractor._is_valid_email("a@b.c") is False


def test_is_valid_email_rejects_short_tld() -> None:
    """Reject domains with one-character TLDs."""
    extractor = EmailExtractor()
    assert extractor._is_valid_email("user@example.c") is False
