"""Framework orchestration layer."""

from pathlib import Path

from resume_parser.application.extractor import ResumeExtractor
from resume_parser.domain.exceptions import UnsupportedFileTypeError
from resume_parser.domain.models import ResumeData
from resume_parser.infrastructure.parsers.factory import DefaultFileParserFactory
from resume_parser.utils.logging import get_logger


class ResumeParserFramework:
    """
    This is the main framework or control piece that is used to parse different resume's
    and extract specific fields from them. It relies on the ResumeExtractor and the FileParser
    abstract classes.
    """

    def __init__(self, extractor: ResumeExtractor) -> None:
        """Store extractor dependency."""
        self._logger = get_logger(__name__)
        self._extractor = extractor

    def parse_resume(self, file_path: str) -> ResumeData:
        """Parse a resume file path and return `ResumeData`."""
        path = Path(file_path)
        if not path.exists():
            self._logger.error(f"Resume file not found: {path}")
            raise FileNotFoundError(f"Resume file not found: {path}")

        try:
            parser_factory = DefaultFileParserFactory()
            parser = parser_factory.create(path)
        except UnsupportedFileTypeError as exc:
            self._logger.error(f"Unsupported resume file type for '{path.name}': {exc}")
            raise
        except Exception as exc:
            self._logger.exception(f"Unable to resolve parser for file '{path.name}': {exc}")
            raise

        try:
            self._logger.info(f"Parsing resume: {path.name}")
            text = parser.get_text(path)
        except Exception as exc:
            self._logger.exception(f"File parsing failed for '{path.name}': {exc}")
            raise

        try:
            return self._extractor.extract_all(text)
        except Exception as exc:
            self._logger.exception(f"Field extraction failed for '{path.name}': {exc}")
            raise
