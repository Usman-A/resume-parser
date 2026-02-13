from collections.abc import Iterator
from pathlib import Path
from types import TracebackType
from typing import Literal

import pytest

from resume_parser.infrastructure.parsers.pdf_parser import PDFParser


class FakeLogger:
    """Simple logger stub for parser test assertions."""

    def __init__(self) -> None:
        """Store captured log messages."""
        self.error_messages: list[str] = []
        self.warning_messages: list[str] = []
        self.exception_messages: list[str] = []

    def error(self, message: str) -> None:
        """Record error messages."""
        self.error_messages.append(message)

    def warning(self, message: str) -> None:
        """Record warning messages."""
        self.warning_messages.append(message)

    def exception(self, message: str) -> None:
        """Record exception messages."""
        self.exception_messages.append(message)

    def debug(self, _message: str) -> None:
        """Ignore debug messages in tests."""


class FakePage:
    """Fake PDF page that can return text or raise."""

    def __init__(self, result: str | Exception, links: list[dict[str, str]] | None = None) -> None:
        """Set page behavior for `get_text`."""
        self._result = result
        self._links = links or []

    def get_text(self, mode: str) -> str:
        """Return page text or raise configured error."""
        if mode != "text":
            raise ValueError("unexpected mode")
        if isinstance(self._result, Exception):
            raise self._result
        return self._result

    def get_links(self) -> list[dict[str, str]]:
        """Return fake PDF links."""
        return self._links


class FakeDocument:
    """Fake fitz document context manager."""

    def __init__(self, pages: list[FakePage]) -> None:
        """Store fake pages."""
        self._pages = pages

    def __enter__(self) -> "FakeDocument":
        """Return context-managed fake document."""
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> Literal[False]:
        """Do not suppress exceptions."""
        return False

    def __iter__(self) -> Iterator[FakePage]:
        """Iterate fake pages in insertion order."""
        return iter(self._pages)

    def __len__(self) -> int:
        """Return number of fake pages."""
        return len(self._pages)


def _build_parser_with_fake_logger(monkeypatch: pytest.MonkeyPatch) -> tuple[PDFParser, FakeLogger]:
    """Create parser instance wired with a fake logger."""
    fake_logger = FakeLogger()
    monkeypatch.setattr(
        "resume_parser.infrastructure.parsers.pdf_parser.get_logger",
        lambda *_args, **_kwargs: fake_logger,
    )
    return PDFParser(), fake_logger


def test_get_text_raises_value_error_for_unsupported_suffix(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Reject non-PDF paths before file access."""
    parser, fake_logger = _build_parser_with_fake_logger(monkeypatch)

    bad_path = tmp_path / "resume.txt"
    with pytest.raises(ValueError, match="Unsupported file type for PDFParser:"):
        parser.get_text(bad_path)

    assert fake_logger.error_messages


def test_get_text_raises_file_not_found_for_missing_pdf(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Raise when PDF path does not exist."""
    parser, fake_logger = _build_parser_with_fake_logger(monkeypatch)

    missing = tmp_path / "missing.pdf"
    with pytest.raises(FileNotFoundError, match="PDFParser file not found"):
        parser.get_text(missing)

    assert fake_logger.error_messages


def test_get_text_returns_joined_non_empty_page_text(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Join non-empty page text in order."""
    parser, _ = _build_parser_with_fake_logger(monkeypatch)

    pdf_path = tmp_path / "resume.pdf"
    pdf_path.write_bytes(b"%PDF-1.7")

    pages = [FakePage("First"), FakePage("   "), FakePage("Second")]
    monkeypatch.setattr(
        "resume_parser.infrastructure.parsers.pdf_parser.fitz.open",
        lambda _path: FakeDocument(pages),
    )

    assert parser.get_text(pdf_path) == "First\nSecond"


def test_get_text_logs_warning_when_page_read_fails(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Continue after per-page extraction errors."""
    parser, fake_logger = _build_parser_with_fake_logger(monkeypatch)

    pdf_path = tmp_path / "resume.pdf"
    pdf_path.write_bytes(b"%PDF-1.7")

    pages = [FakePage(RuntimeError("bad page")), FakePage("Recovered")]
    monkeypatch.setattr(
        "resume_parser.infrastructure.parsers.pdf_parser.fitz.open",
        lambda _path: FakeDocument(pages),
    )

    assert parser.get_text(pdf_path) == "Recovered"
    assert fake_logger.warning_messages


def test_get_text_appends_mailto_links(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Include mailto links in parsed output for downstream email extraction."""
    parser, _ = _build_parser_with_fake_logger(monkeypatch)

    pdf_path = tmp_path / "resume.pdf"
    pdf_path.write_bytes(b"%PDF-1.7")

    pages = [
        FakePage(
            "Candidate Name",
            links=[{"uri": "mailto:person%40example.com"}, {"uri": "https://example.com"}],
        )
    ]
    monkeypatch.setattr(
        "resume_parser.infrastructure.parsers.pdf_parser.fitz.open",
        lambda _path: FakeDocument(pages),
    )

    assert parser.get_text(pdf_path) == "Candidate Name\nmailto:person@example.com"


def test_get_text_logs_warning_when_no_text_extracted(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Warn when every parsed page is empty."""
    parser, fake_logger = _build_parser_with_fake_logger(monkeypatch)

    pdf_path = tmp_path / "resume.pdf"
    pdf_path.write_bytes(b"%PDF-1.7")

    pages = [FakePage(" "), FakePage("\n")]
    monkeypatch.setattr(
        "resume_parser.infrastructure.parsers.pdf_parser.fitz.open",
        lambda _path: FakeDocument(pages),
    )

    assert parser.get_text(pdf_path) == ""
    assert any("No text extracted from PDF" in msg for msg in fake_logger.warning_messages)


def test_get_text_re_raises_when_document_open_fails(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Log and re-raise parser-level exceptions from fitz."""
    parser, fake_logger = _build_parser_with_fake_logger(monkeypatch)

    pdf_path = tmp_path / "resume.pdf"
    pdf_path.write_bytes(b"%PDF-1.7")

    def boom(_path: Path) -> FakeDocument:
        raise RuntimeError("open failed")

    monkeypatch.setattr("resume_parser.infrastructure.parsers.pdf_parser.fitz.open", boom)

    with pytest.raises(RuntimeError, match="open failed"):
        parser.get_text(pdf_path)

    assert fake_logger.exception_messages
