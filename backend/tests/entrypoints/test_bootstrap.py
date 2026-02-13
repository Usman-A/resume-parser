from resume_parser.application.extractor import ResumeExtractor
from resume_parser.application.framework import ResumeParserFramework
from resume_parser.entrypoints.bootstrap import build_framework


def test_build_framework_returns_framework_with_default_extractors() -> None:
    """Build framework with the expected extractor wiring."""
    framework = build_framework()

    assert isinstance(framework, ResumeParserFramework)
    assert isinstance(framework._extractor, ResumeExtractor)
    fields = framework._extractor.get_available_fields()
    assert set(fields) == {"name", "email", "skills"}
