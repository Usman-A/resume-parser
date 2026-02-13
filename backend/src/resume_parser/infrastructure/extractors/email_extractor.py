"""Regex based email FieldExtractor implementation"""

import re
from urllib.parse import unquote

from resume_parser.domain.interfaces import FieldExtractor
from resume_parser.utils.logging import get_logger


class EmailExtractor(FieldExtractor[str]):
    """Extracts the first email from resume text."""

    _EMAIL_PATTERN = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
    _MAILTO_PATTERN = re.compile(r"mailto:([^\s?\"'<>]+)", re.IGNORECASE)

    def __init__(self) -> None:
        """Initialize logger."""
        self._logger = get_logger(__name__)

    def extract(self, text: str) -> str:
        """Return first email from `mailto:` or body text."""
        if not text.strip():
            self._logger.warning("Email extraction received empty text")
            return ""

        try:
            from_mailto = self._extract_from_mailto(text)
            if from_mailto:
                return from_mailto

            from_text = self._extract_with_regex(text)
            if not from_text:
                self._logger.warning("No email address found in resume text")
            return from_text
        except Exception as exc:
            self._logger.exception(f"Email extraction failed: {exc}")
            return ""

    def _extract_from_mailto(self, text: str) -> str:
        match = self._MAILTO_PATTERN.search(text)
        if not match:
            return ""

        candidate = unquote(match.group(1)).strip()
        if "@" in candidate:
            self._logger.debug("Email extracted from mailto link")
            return candidate
        return ""

    def _extract_with_regex(self, text: str) -> str:
        match = self._EMAIL_PATTERN.search(text)
        if not match:
            return ""
        self._logger.debug("Email extracted with regex from resume text")
        return match.group(0)
