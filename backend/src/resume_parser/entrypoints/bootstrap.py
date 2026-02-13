from resume_parser.application.extractor import ResumeExtractor
from resume_parser.application.framework import ResumeParserFramework
from resume_parser.infrastructure.extractors import EmailExtractor, NameExtractor, SkillsExtractor


def build_framework() -> ResumeParserFramework:
    """Builds framework with assignment-required default extractors."""
    extractor = ResumeExtractor(
        {
            "name": NameExtractor(),
            "email": EmailExtractor(),
            "skills": SkillsExtractor(),
        }
    )
    return ResumeParserFramework(extractor=extractor)
