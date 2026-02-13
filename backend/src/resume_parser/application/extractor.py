"""Resume extraction coordinator."""

from collections.abc import Callable, Sequence

from resume_parser.domain.exceptions import ExtractorConfigurationError
from resume_parser.domain.interfaces import FieldExtractor
from resume_parser.domain.models import ResumeData
from resume_parser.utils.logging import get_logger


class ResumeExtractor:
    """Coordinate required field extractors and return `ResumeData`."""

    _REQUIRED_FIELDS = ("name", "email", "skills")

    def __init__(self, field_extractors: dict[str, FieldExtractor[object]]) -> None:
        """Initialize extractors.

        Required fields must be present, but extra extractors are allowed.
        """
        self._logger = get_logger(__name__)
        missing = [field for field in self._REQUIRED_FIELDS if field not in field_extractors]
        if missing:
            message = f"Missing field extractors: {', '.join(missing)}"
            self._logger.error(message)
            raise ExtractorConfigurationError(message)

        self._field_extractors = field_extractors
        extra_fields = [field for field in field_extractors if field not in self._REQUIRED_FIELDS]
        if extra_fields:
            self._logger.info(
                f"Extra extractors configured (ignored in ResumeData): {extra_fields}"
            )
        self._logger.info(
            f"ResumeExtractor initialized with fields: {list(field_extractors.keys())}"
        )

    def extract_all(self, text: str) -> ResumeData:
        """Extract name, email, and skills from resume text."""
        if not text.strip():
            self._logger.warning("Received empty resume text for extraction")
            return ResumeData(name="", email="", skills=[])
        self._logger.debug(f"Starting extraction on text length: {len(text)} chars")

        normalizers: dict[str, Callable[[object | None], object]] = {
            "name": self._normalize_string,
            "email": self._normalize_string,
            "skills": self._normalize_skills,
        }
        extracted: dict[str, object] = {}
        for field_name in self._REQUIRED_FIELDS:
            raw_value = self._extract_field(text, field_name)
            raw_type = type(raw_value).__name__ if raw_value is not None else "NoneType"
            self._logger.debug(f"Field '{field_name}' raw extractor output type: {raw_type}")
            extracted[field_name] = normalizers[field_name](raw_value)
            normalized_type = type(extracted[field_name]).__name__
            self._logger.debug(
                f"Field '{field_name}' normalized output type: {normalized_type}"
            )

        name = str(extracted["name"])
        email = str(extracted["email"])
        skills = extracted["skills"]
        if not isinstance(skills, list):
            self._logger.warning("Skills normalization produced invalid type; defaulting to []")
            skills = []

        if name == "":
            self._logger.warning("Name extraction returned empty value")
        if email == "":
            self._logger.warning("Email extraction returned empty value")
        if len(skills) == 0:
            self._logger.warning("Skills extraction returned empty value")

        self._logger.debug(
            "Extraction summary: "
            f"name_present={bool(name)}, "
            f"email_present={bool(email)}, "
            f"skills_count={len(skills)}"
        )
        return ResumeData(name=name, email=email, skills=skills)

    def extract_field(self, text: str, field_name: str) -> object | None:
        """Extract one configured field from resume text."""
        if field_name not in self._field_extractors:
            available = ", ".join(self.get_available_fields())
            raise ValueError(f"Unknown field '{field_name}'. Available fields: {available}")

        if not text.strip():
            self._logger.warning(f"Received empty resume text for '{field_name}' extraction")
            return None

        return self._extract_field(text, field_name)

    def get_available_fields(self) -> list[str]:
        """Return configured field names."""
        return list(self._field_extractors.keys())

    def _extract_field(self, text: str, field_name: str) -> object | None:
        """Execute one field extractor with error handling."""
        try:
            self._logger.debug(f"Extracting field '{field_name}'")
            return self._field_extractors[field_name].extract(text)
        except Exception as exc:
            self._logger.exception(f"Extraction failed for field '{field_name}': {exc}")
            return None

    def _normalize_string(self, value: object | None) -> str:
        """Normalize string-like field output."""
        if value is None:
            return ""
        normalized = str(value).strip()
        return normalized

    def _normalize_skills(self, value: object | None) -> list[str]:
        """Normalize skills output into a list of non-empty strings."""
        if value is None:
            return []

        if not isinstance(value, Sequence) or isinstance(value, str):
            self._logger.warning("Skills extractor did not return a sequence; defaulting to []")
            return []

        normalized_skills = [str(skill).strip() for skill in value if str(skill).strip()]
        self._logger.debug(f"Normalized skills count: {len(normalized_skills)}")
        return normalized_skills
