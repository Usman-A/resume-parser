from collections.abc import Mapping
from pathlib import Path
from subprocess import CompletedProcess
from types import SimpleNamespace

import pytest

from resume_parser.infrastructure.parsers.word_parser import WordParser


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


class FakeParagraph:
    """Fake DOCX paragraph that can return text or raise on access."""

    def __init__(self, value: str | Exception) -> None:
        """Store paragraph behavior."""
        self._value = value

    @property
    def text(self) -> str:
        """Return paragraph text or raise."""
        if isinstance(self._value, Exception):
            raise self._value
        return self._value


class FakeCell:
    """Fake DOCX table cell."""

    def __init__(self, text: str) -> None:
        """Store cell text."""
        self.text = text


class FakeRow:
    """Fake DOCX table row."""

    def __init__(self, cells: list[FakeCell]) -> None:
        """Store row cells."""
        self.cells = cells


class FakeTable:
    """Fake DOCX table."""

    def __init__(self, rows: list[FakeRow]) -> None:
        """Store table rows."""
        self.rows = rows


class FakeHeaderFooter:
    """Fake DOCX header/footer container."""

    def __init__(
        self,
        paragraphs: list[FakeParagraph],
        rels: Mapping[str, object] | None = None,
    ) -> None:
        """Store container paragraphs."""
        self.paragraphs = paragraphs
        self.part = SimpleNamespace(rels=dict(rels or {}))


class FakeSection:
    """Fake DOCX section with header/footer."""

    def __init__(self, header: FakeHeaderFooter, footer: FakeHeaderFooter) -> None:
        """Store section header and footer."""
        self.header = header
        self.footer = footer


class FakeDocument:
    """Fake document object returned by python-docx."""

    def __init__(
        self,
        paragraphs: list[FakeParagraph],
        rels: Mapping[str, object] | None = None,
        tables: list[FakeTable] | None = None,
        sections: list[FakeSection] | None = None,
    ) -> None:
        """Store fake paragraphs and relationship map."""
        self.paragraphs = paragraphs
        self.tables = tables or []
        self.sections = sections or []
        self.part = SimpleNamespace(rels=dict(rels or {}))


class FakeRelationship:
    """Fake DOCX relationship object used for hyperlink targets."""

    def __init__(self, reltype: str, target_ref: str) -> None:
        """Store relationship metadata."""
        self.reltype = reltype
        self.target_ref = target_ref


def _build_parser_with_fake_logger(
    monkeypatch: pytest.MonkeyPatch,
) -> tuple[WordParser, FakeLogger]:
    """Create parser instance wired with fake logger."""
    fake_logger = FakeLogger()
    monkeypatch.setattr(
        "resume_parser.infrastructure.parsers.word_parser.get_logger",
        lambda *_args, **_kwargs: fake_logger,
    )
    return WordParser(), fake_logger


def test_get_text_raises_value_error_for_unsupported_suffix(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Reject non-DOCX paths before file access."""
    parser, fake_logger = _build_parser_with_fake_logger(monkeypatch)

    bad_path = tmp_path / "resume.pdf"
    with pytest.raises(ValueError, match="Unsupported file type for WordParser:"):
        parser.get_text(bad_path)

    assert fake_logger.error_messages


def test_get_text_raises_file_not_found_for_missing_docx(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Raise when DOCX file path does not exist."""
    parser, fake_logger = _build_parser_with_fake_logger(monkeypatch)

    missing = tmp_path / "missing.docx"
    with pytest.raises(FileNotFoundError, match="WordParser file not found"):
        parser.get_text(missing)

    assert fake_logger.error_messages


def test_get_text_returns_joined_non_empty_paragraph_text(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Join non-empty paragraph text in order."""
    parser, _ = _build_parser_with_fake_logger(monkeypatch)

    docx_path = tmp_path / "resume.docx"
    docx_path.write_bytes(b"docx")

    fake_document = FakeDocument(
        [FakeParagraph("First"), FakeParagraph("   "), FakeParagraph("Second")]
    )
    monkeypatch.setattr(
        "resume_parser.infrastructure.parsers.word_parser.Document",
        lambda _path: fake_document,
    )

    assert parser.get_text(docx_path) == "First\nSecond"


def test_get_text_doc_uses_antiword_output(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Parse legacy DOC files with antiword output."""
    parser, _ = _build_parser_with_fake_logger(monkeypatch)

    doc_path = tmp_path / "resume.doc"
    doc_path.write_bytes(b"doc")

    monkeypatch.setattr(
        "resume_parser.infrastructure.parsers.word_parser.subprocess.run",
        lambda *_args, **_kwargs: CompletedProcess(
            args=["antiword", str(doc_path)],
            returncode=0,
            stdout="Legacy doc text",
            stderr="",
        ),
    )

    assert parser.get_text(doc_path) == "Legacy doc text"


def test_get_text_docx_appends_mailto_links(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Include mailto links from DOCX relationships in parsed output."""
    parser, _ = _build_parser_with_fake_logger(monkeypatch)

    docx_path = tmp_path / "resume.docx"
    docx_path.write_bytes(b"docx")

    rels = {
        "rId1": FakeRelationship(
            "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
            "mailto:person%40example.com",
        ),
        "rId2": FakeRelationship(
            "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
            "https://example.com",
        ),
    }
    fake_document = FakeDocument([FakeParagraph("Candidate Name")], rels=rels)
    monkeypatch.setattr(
        "resume_parser.infrastructure.parsers.word_parser.Document",
        lambda _path: fake_document,
    )

    assert parser.get_text(docx_path) == "Candidate Name\nmailto:person@example.com"


def test_get_text_docx_includes_table_and_header_footer_text(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Include text from DOCX tables, headers, and footers."""
    parser, _ = _build_parser_with_fake_logger(monkeypatch)

    docx_path = tmp_path / "resume.docx"
    docx_path.write_bytes(b"docx")

    fake_document = FakeDocument(
        paragraphs=[FakeParagraph("Body Name")],
        tables=[FakeTable(rows=[FakeRow(cells=[FakeCell("Table Name")])])],
        sections=[
            FakeSection(
                header=FakeHeaderFooter([FakeParagraph("Header Name")]),
                footer=FakeHeaderFooter([FakeParagraph("Footer Name")]),
            )
        ],
    )
    monkeypatch.setattr(
        "resume_parser.infrastructure.parsers.word_parser.Document",
        lambda _path: fake_document,
    )

    assert parser.get_text(docx_path) == "Body Name\nTable Name\nHeader Name\nFooter Name"


def test_get_text_docx_collects_mailto_links_from_header_relationships(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Include header/footer hyperlink mailto targets in parsed output."""
    parser, _ = _build_parser_with_fake_logger(monkeypatch)

    docx_path = tmp_path / "resume.docx"
    docx_path.write_bytes(b"docx")

    header_rels = {
        "rIdHeader1": FakeRelationship(
            "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
            "mailto:header.person%40example.com",
        )
    }
    fake_document = FakeDocument(
        paragraphs=[FakeParagraph("Candidate")],
        sections=[
            FakeSection(
                header=FakeHeaderFooter([FakeParagraph("Email")], rels=header_rels),
                footer=FakeHeaderFooter([FakeParagraph("")]),
            )
        ],
    )
    monkeypatch.setattr(
        "resume_parser.infrastructure.parsers.word_parser.Document",
        lambda _path: fake_document,
    )

    assert parser.get_text(docx_path) == "Candidate\nEmail\nmailto:header.person@example.com"


def test_get_text_doc_raises_when_antiword_missing(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Raise clear error when antiword is not installed."""
    parser, fake_logger = _build_parser_with_fake_logger(monkeypatch)

    doc_path = tmp_path / "resume.doc"
    doc_path.write_bytes(b"doc")

    def missing_antiword(*_args: object, **_kwargs: object) -> CompletedProcess[str]:
        raise FileNotFoundError("antiword not found")

    monkeypatch.setattr(
        "resume_parser.infrastructure.parsers.word_parser.subprocess.run",
        missing_antiword,
    )

    with pytest.raises(RuntimeError, match="antiword is required to parse .doc files"):
        parser.get_text(doc_path)

    assert fake_logger.error_messages


def test_get_text_doc_raises_when_antiword_fails(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Raise when antiword returns a non-zero exit code."""
    parser, fake_logger = _build_parser_with_fake_logger(monkeypatch)

    doc_path = tmp_path / "resume.doc"
    doc_path.write_bytes(b"doc")

    monkeypatch.setattr(
        "resume_parser.infrastructure.parsers.word_parser.subprocess.run",
        lambda *_args, **_kwargs: CompletedProcess(
            args=["antiword", str(doc_path)],
            returncode=1,
            stdout="",
            stderr="bad doc",
        ),
    )

    with pytest.raises(RuntimeError, match="Failed to parse DOC file"):
        parser.get_text(doc_path)

    assert fake_logger.error_messages


def test_get_text_logs_warning_when_paragraph_read_fails(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Continue parsing after paragraph-level failures."""
    parser, fake_logger = _build_parser_with_fake_logger(monkeypatch)

    docx_path = tmp_path / "resume.docx"
    docx_path.write_bytes(b"docx")

    fake_document = FakeDocument(
        [FakeParagraph(RuntimeError("bad paragraph")), FakeParagraph("ok")]
    )
    monkeypatch.setattr(
        "resume_parser.infrastructure.parsers.word_parser.Document",
        lambda _path: fake_document,
    )

    assert parser.get_text(docx_path) == "ok"
    assert fake_logger.warning_messages


def test_get_text_logs_warning_when_no_text_extracted(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Warn when extracted DOCX text is empty."""
    parser, fake_logger = _build_parser_with_fake_logger(monkeypatch)

    docx_path = tmp_path / "resume.docx"
    docx_path.write_bytes(b"docx")

    fake_document = FakeDocument([FakeParagraph(" "), FakeParagraph("\n")])
    monkeypatch.setattr(
        "resume_parser.infrastructure.parsers.word_parser.Document",
        lambda _path: fake_document,
    )

    assert parser.get_text(docx_path) == ""
    assert any("No text extracted from DOCX" in msg for msg in fake_logger.warning_messages)


def test_get_text_re_raises_when_document_parse_fails(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Log and re-raise parser-level exceptions from python-docx."""
    parser, fake_logger = _build_parser_with_fake_logger(monkeypatch)

    docx_path = tmp_path / "resume.docx"
    docx_path.write_bytes(b"docx")

    def boom(_path: str) -> FakeDocument:
        raise RuntimeError("doc open failed")

    monkeypatch.setattr("resume_parser.infrastructure.parsers.word_parser.Document", boom)

    with pytest.raises(RuntimeError, match="doc open failed"):
        parser.get_text(docx_path)

    assert fake_logger.exception_messages
