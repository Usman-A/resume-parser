"""Some custom domain level exceptions for more contextual errors."""


class ResumeParserError(Exception):
    """Base exception for resume parser domain errors."""


class UnsupportedFileTypeError(ResumeParserError):
    """Raised when no parser supports a file extension."""


class ExtractorConfigurationError(ResumeParserError):
    """Raised when required field extractors are not configured."""
