from resume_parser.application.extractor import ResumeExtractor
from resume_parser.application.framework import ResumeParserFramework
from resume_parser.infrastructure.extractors import EmailExtractor, NameExtractor, SkillsExtractor
from resume_parser.utils.logging import get_logger


def build_framework() -> ResumeParserFramework:
    """Builds framework with assignment-required default extractors."""
    logger = get_logger(__name__)
    logger.debug("Building default ResumeParserFramework")
    extractor = ResumeExtractor(
        {
            "name": NameExtractor(),
            "email": EmailExtractor(),
            "skills": SkillsExtractor(),
        }
    )
    logger.debug("Default ResumeParserFramework built successfully")
    return ResumeParserFramework(extractor=extractor)
