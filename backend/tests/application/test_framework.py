from pathlib import Path

import pytest

from resume_parser.application.extractor import ResumeExtractor
from resume_parser.application.framework import ResumeParserFramework
from resume_parser.domain.exceptions import UnsupportedFileTypeError
from resume_parser.domain.interfaces import FieldExtractor, FileParser
from resume_parser.domain.models import ResumeData


class FakeParser(FileParser):
    """Fake file parser for framework tests."""

    def __init__(self, text: str = "resume text", raises: Exception | None = None) -> None:
        """Store parser behavior for test runs."""
        self._text = text
        self._raises = raises
        self.calls: list[Path] = []

    def validate_path(self, path: Path) -> None:
        """No-op validation for test parser."""
        _ = path

    def get_text(self, path: Path) -> str:
        """Return configured text or raise configured exception."""
        self.calls.append(path)
        if self._raises is not None:
            raise self._raises
        return self._text


class FakeFactory:
    """Fake parser factory for framework tests."""

    def __init__(self, parser: FileParser | None = None, raises: Exception | None = None) -> None:
        """Store factory behavior for test runs."""
        self._parser = parser
        self._raises = raises
        self.calls: list[Path] = []

    def create(self, path: Path) -> FileParser:
        """Return configured parser or raise configured exception."""
        self.calls.append(path)
        if self._raises is not None:
            raise self._raises
        if self._parser is None:
            raise ValueError("Parser not configured")
        return self._parser


class StubFieldExtractor(FieldExtractor[object]):
    """Simple field extractor for building a real ResumeExtractor in tests."""

    def __init__(self, value: object) -> None:
        """Store constant extraction value."""
        self._value = value

    def extract(self, text: str) -> object:
        """Return configured value for every call."""
        _ = text
        return self._value


def _make_extractor() -> ResumeExtractor:
    """Build a valid `ResumeExtractor` for framework tests."""
    return ResumeExtractor(
        {
            "name": StubFieldExtractor("John Doe"),
            "email": StubFieldExtractor("john@example.com"),
            "skills": StubFieldExtractor(["Python"]),
        }
    )


def test_parse_resume_happy_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Parse file once and return extracted resume data."""
    file_path = tmp_path / "resume.pdf"
    file_path.write_text("dummy")

    parser = FakeParser(text="normalized resume text")
    factory = FakeFactory(parser=parser)
    monkeypatch.setattr(
        "resume_parser.application.framework.DefaultFileParserFactory",
        lambda: factory,
    )
    extractor = _make_extractor()
    framework = ResumeParserFramework(extractor=extractor)

    result = framework.parse_resume(str(file_path))

    assert result.name == "John Doe"
    assert result.email == "john@example.com"
    assert result.skills == ["Python"]
    assert factory.calls == [file_path]
    assert parser.calls == [file_path]


def test_parse_resume_raises_when_file_missing(tmp_path: Path) -> None:
    """Raise clear error when file path does not exist."""
    missing_path = tmp_path / "missing.pdf"
    framework = ResumeParserFramework(extractor=_make_extractor())

    with pytest.raises(FileNotFoundError, match="Resume file not found"):
        framework.parse_resume(str(missing_path))


def test_parse_resume_re_raises_factory_error(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Re-raise parser factory errors with logging."""
    file_path = tmp_path / "resume.pdf"
    file_path.write_text("dummy")

    factory = FakeFactory(raises=ValueError("unsupported suffix"))
    monkeypatch.setattr(
        "resume_parser.application.framework.DefaultFileParserFactory",
        lambda: factory,
    )
    framework = ResumeParserFramework(
        extractor=_make_extractor(),
    )
    with pytest.raises(ValueError, match="unsupported suffix"):
        framework.parse_resume(str(file_path))


def test_parse_resume_re_raises_unsupported_file_type_error(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Re-raise unsupported-file errors from parser factory."""
    file_path = tmp_path / "resume.pdf"
    file_path.write_text("dummy")

    factory = FakeFactory(raises=UnsupportedFileTypeError("Unsupported resume file type: .txt"))
    monkeypatch.setattr(
        "resume_parser.application.framework.DefaultFileParserFactory",
        lambda: factory,
    )

    framework = ResumeParserFramework(extractor=_make_extractor())
    with pytest.raises(UnsupportedFileTypeError, match="Unsupported resume file type: .txt"):
        framework.parse_resume(str(file_path))


def test_parse_resume_re_raises_parser_error(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Re-raise parser errors with logging."""
    file_path = tmp_path / "resume.pdf"
    file_path.write_text("dummy")

    factory = FakeFactory(parser=FakeParser(raises=RuntimeError("bad file")))
    monkeypatch.setattr(
        "resume_parser.application.framework.DefaultFileParserFactory",
        lambda: factory,
    )
    framework = ResumeParserFramework(
        extractor=_make_extractor(),
    )
    with pytest.raises(RuntimeError, match="bad file"):
        framework.parse_resume(str(file_path))


def test_parse_resume_re_raises_extractor_error(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Re-raise extraction errors with logging."""
    file_path = tmp_path / "resume.pdf"
    file_path.write_text("dummy")

    extractor = _make_extractor()

    def raise_extract_error(_text: str) -> ResumeData:
        raise RuntimeError("extract failed")

    monkeypatch.setattr(extractor, "extract_all", raise_extract_error)
    factory = FakeFactory(parser=FakeParser(text="resume text"))
    monkeypatch.setattr(
        "resume_parser.application.framework.DefaultFileParserFactory",
        lambda: factory,
    )

    framework = ResumeParserFramework(extractor=extractor)
    with pytest.raises(RuntimeError, match="extract failed"):
        framework.parse_resume(str(file_path))
