"""Parser factory implementation based on file extension."""

from pathlib import Path

from resume_parser.domain.exceptions import UnsupportedFileTypeError
from resume_parser.domain.interfaces import FileParser, FileParserFactory
from resume_parser.infrastructure.parsers.pdf_parser import PDFParser
from resume_parser.infrastructure.parsers.word_parser import WordParser
from resume_parser.utils.logging import get_logger


class DefaultFileParserFactory(FileParserFactory):
    """Creates `FileParser` objects based on file extensions.

    For example:
    A `.pdf` results in a `PDFParser`, and a `.docx` or `.doc` results in a `WordParser`.
    """

    def __init__(self, parsers: dict[str, FileParser] | None = None) -> None:
        """Instantiates a file extension-based file parser factory."""
        self._logger = get_logger(__name__)
        self._parsers = parsers or {
            ".pdf": PDFParser(),
            ".doc": WordParser(),
            ".docx": WordParser(),
        }

    def create(self, path: Path) -> FileParser:
        """Returns a parser instance for the provided file path.

        Currently, only PDF and Word (.doc/.docx) files are supported.
        """
        suffix = path.suffix.lower()
        self._logger.debug(f"Resolving parser for suffix: {suffix}")
        parser = self._parsers.get(suffix)
        if parser is None:
            self._logger.error(f"Unsupported resume extension: {suffix}")
            raise UnsupportedFileTypeError(f"Unsupported resume file type: {suffix}")
        self._logger.debug(f"Resolved parser: {parser.__class__.__name__}")
        return parser
