"""Framework orchestration layer."""

from pathlib import Path

from resume_parser.application.extractor import ResumeExtractor
from resume_parser.domain.exceptions import UnsupportedFileTypeError
from resume_parser.domain.models import ResumeData
from resume_parser.infrastructure.parsers.factory import DefaultFileParserFactory
from resume_parser.utils.logging import get_logger


class ResumeParserFramework:
    """Framework service that coordinates parser selection and field extraction."""

    def __init__(self, extractor: ResumeExtractor) -> None:
        """Store extractor dependency."""
        self._logger = get_logger(__name__)
        self._extractor = extractor

    def parse_resume(self, file_path: str) -> ResumeData:
        """Parse a resume file path and return `ResumeData`."""
        path = Path(file_path)
        self._logger.debug(f"Starting parse pipeline for file path: {path}")
        if not path.exists():
            self._logger.error(f"Resume file not found: {path}")
            raise FileNotFoundError(f"Resume file not found: {path}")

        try:
            parser_factory = DefaultFileParserFactory()
            parser = parser_factory.create(path)
            self._logger.debug(
                f"Selected parser '{parser.__class__.__name__}' for file '{path.name}'"
            )
        except UnsupportedFileTypeError as exc:
            self._logger.error(f"Unsupported resume file type for '{path.name}': {exc}")
            raise
        except Exception as exc:
            self._logger.exception(f"Unable to resolve parser for file '{path.name}': {exc}")
            raise

        try:
            self._logger.info(f"Parsing resume: {path.name}")
            text = parser.get_text(path)
            self._logger.debug(f"Parsed text length for '{path.name}': {len(text)} chars")
        except Exception as exc:
            self._logger.exception(f"File parsing failed for '{path.name}': {exc}")
            raise

        try:
            self._logger.debug(f"Starting field extraction for '{path.name}'")
            return self._extractor.extract_all(text)
        except Exception as exc:
            self._logger.exception(f"Field extraction failed for '{path.name}': {exc}")
            raise
