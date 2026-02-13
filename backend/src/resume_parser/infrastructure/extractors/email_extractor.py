"""Regex based email FieldExtractor implementation."""

import re
from urllib.parse import unquote

from resume_parser.domain.interfaces import FieldExtractor
from resume_parser.utils.logging import get_logger


class EmailExtractor(FieldExtractor[str]):
    """Extracts the first email from resume text."""

    _EMAIL_PATTERN = re.compile(
        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
        re.IGNORECASE,
    )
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
            self._logger.debug("Email extraction: scanning for mailto link")
            candidates = self._extract_from_mailto(text)

            self._logger.debug("Email extraction: mailto not found, scanning with regex")
            candidates.extend(self._extract_with_regex(text))

            email = self._select_first_valid_email(candidates)
            if not email:
                self._logger.warning("No email address found in resume text")
            return email
        except Exception as exc:
            self._logger.exception(f"Email extraction failed: {exc}")
            return ""

    def _extract_from_mailto(self, text: str) -> list[str]:
        """Extract email candidates from mailto links."""
        matches = self._MAILTO_PATTERN.findall(text)
        if not matches:
            return []

        candidates = [unquote(match).strip() for match in matches]
        if candidates:
            self._logger.debug(f"Email extraction: found {len(candidates)} mailto candidate(s)")
        return candidates

    def _extract_with_regex(self, text: str) -> list[str]:
        """Extract email candidates from text using regex."""
        matches = self._EMAIL_PATTERN.findall(text)
        if matches:
            self._logger.debug(f"Email extraction: found {len(matches)} regex candidate(s)")
        return matches

    def _select_first_valid_email(self, candidates: list[str]) -> str:
        """Filter and return first valid email candidate."""
        for candidate in candidates:
            normalized = self._normalize_email_candidate(candidate)
            if not normalized:
                continue
            if self._is_valid_email(normalized):
                return normalized
        return ""

    def _normalize_email_candidate(self, candidate: str) -> str:
        """Normalize candidate email value for validation."""
        normalized = candidate.strip().strip(".,;:()[]{}<>").lower()
        if normalized.startswith("mailto:"):
            normalized = normalized.removeprefix("mailto:").strip()
        return normalized

    def _is_valid_email(self, email: str) -> bool:
        """Apply lightweight validation checks beyond regex match."""
        if not (6 <= len(email) <= 254):
            return False
        if "@" not in email:
            return False
        local_part, domain = email.rsplit("@", 1)
        if not local_part or "." not in domain:
            return False
        if " " in email:
            return False
        tld = domain.rsplit(".", 1)[-1]
        return len(tld) >= 2
