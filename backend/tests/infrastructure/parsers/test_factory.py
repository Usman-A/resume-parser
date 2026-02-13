from pathlib import Path

import pytest

from resume_parser.domain.exceptions import UnsupportedFileTypeError
from resume_parser.domain.interfaces import FileParser
from resume_parser.infrastructure.parsers.factory import DefaultFileParserFactory
from resume_parser.infrastructure.parsers.pdf_parser import PDFParser
from resume_parser.infrastructure.parsers.word_parser import WordParser


class FakeLogger:
    """Simple logger stub for factory test assertions."""

    def __init__(self) -> None:
        """Store captured error logs."""
        self.error_messages: list[str] = []

    def error(self, message: str) -> None:
        """Record error messages."""
        self.error_messages.append(message)

    def debug(self, _message: str) -> None:
        """Ignore debug messages in tests."""


class FakeParser(FileParser):
    """Lightweight parser used to test custom parser maps."""

    def validate_path(self, path: Path) -> None:
        """No-op path validation for test parser."""
        _ = path

    def get_text(self, path: Path) -> str:
        """Return fixed text for test parser."""
        _ = path
        return "ok"


def test_factory_uses_default_parsers(monkeypatch: pytest.MonkeyPatch) -> None:
    """Create PDF and Word parser instances from default mapping."""
    monkeypatch.setattr(
        "resume_parser.infrastructure.parsers.factory.get_logger",
        lambda *_args, **_kwargs: FakeLogger(),
    )
    factory = DefaultFileParserFactory()

    pdf_parser = factory.create(Path("resume.pdf"))
    doc_parser = factory.create(Path("resume.doc"))
    docx_parser = factory.create(Path("resume.docx"))

    assert isinstance(pdf_parser, PDFParser)
    assert isinstance(doc_parser, WordParser)
    assert isinstance(docx_parser, WordParser)


def test_factory_uses_custom_parser_mapping(monkeypatch: pytest.MonkeyPatch) -> None:
    """Return parser instance from injected parser map."""
    monkeypatch.setattr(
        "resume_parser.infrastructure.parsers.factory.get_logger",
        lambda *_args, **_kwargs: FakeLogger(),
    )
    fake_parser = FakeParser()
    factory = DefaultFileParserFactory(parsers={".txt": fake_parser})

    assert factory.create(Path("resume.txt")) is fake_parser


def test_factory_raises_for_unsupported_extension(monkeypatch: pytest.MonkeyPatch) -> None:
    """Raise and log when no parser exists for a suffix."""
    fake_logger = FakeLogger()
    monkeypatch.setattr(
        "resume_parser.infrastructure.parsers.factory.get_logger",
        lambda *_args, **_kwargs: fake_logger,
    )
    factory = DefaultFileParserFactory(parsers={".pdf": FakeParser()})

    with pytest.raises(UnsupportedFileTypeError, match="Unsupported resume file type: .md"):
        factory.create(Path("resume.md"))

    assert any("Unsupported resume extension: .md" in msg for msg in fake_logger.error_messages)
