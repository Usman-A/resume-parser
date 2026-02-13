import pytest

from resume_parser.infrastructure.extractors.skills_extractor import SkillsExtractor, SkillsResponse


def test_extract_returns_empty_list_for_empty_text() -> None:
    """Return empty list when input resume text is empty."""
    extractor = SkillsExtractor()
    assert extractor.extract("   ") == []


def test_extract_returns_empty_list_when_api_key_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    """Return empty list when GEMINI_API_KEY is not configured."""
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    extractor = SkillsExtractor()
    assert extractor.extract("Python Flask Docker") == []


def test_extract_deduplicates_skills_from_structured_response(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Keep unique skills from structured Gemini response."""

    class FakeStructuredLLM:
        def invoke(self, _prompt: str) -> SkillsResponse:
            return SkillsResponse(skills={"Python", "python", "Flask"})

    class FakeLLM:
        def __init__(self, **_kwargs: object) -> None:
            pass

        def with_structured_output(self, _schema: type[SkillsResponse]) -> FakeStructuredLLM:
            return FakeStructuredLLM()

    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(
        "langchain_google_genai.ChatGoogleGenerativeAI",
        FakeLLM,
    )
    extractor = SkillsExtractor()
    result = extractor.extract("Candidate has Python, python, Flask.")

    assert set(result) == {"Python", "python", "Flask"}


def test_extract_handles_dict_response_with_list(monkeypatch: pytest.MonkeyPatch) -> None:
    """Use dict response payload when model does not return pydantic type."""

    class FakeStructuredLLM:
        def invoke(self, _prompt: str) -> dict[str, list[str]]:
            return {"skills": ["Python", "  Flask  ", "Python"]}

    class FakeLLM:
        def __init__(self, **_kwargs: object) -> None:
            pass

        def with_structured_output(self, _schema: type[SkillsResponse]) -> FakeStructuredLLM:
            return FakeStructuredLLM()

    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(
        "langchain_google_genai.ChatGoogleGenerativeAI",
        FakeLLM,
    )

    extractor = SkillsExtractor()
    result = extractor.extract("Candidate has Python and Flask.")

    assert set(result) == {"Python", "Flask"}


def test_extract_returns_empty_list_for_dict_response_with_non_list_skills(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Return empty list when dict skills payload is not a list."""

    class FakeStructuredLLM:
        def invoke(self, _prompt: str) -> dict[str, str]:
            return {"skills": "Python,Flask"}

    class FakeLLM:
        def __init__(self, **_kwargs: object) -> None:
            pass

        def with_structured_output(self, _schema: type[SkillsResponse]) -> FakeStructuredLLM:
            return FakeStructuredLLM()

    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(
        "langchain_google_genai.ChatGoogleGenerativeAI",
        FakeLLM,
    )

    extractor = SkillsExtractor()
    result = extractor.extract("Candidate has Python and Flask.")

    assert result == []


def test_extract_returns_empty_list_when_llm_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    """Return empty list when Gemini call raises an exception."""

    class FakeLLM:
        def __init__(self, **_kwargs: object) -> None:
            pass

        def with_structured_output(self, _schema: type[SkillsResponse]) -> "FakeLLM":
            return self

        def invoke(self, _prompt: str) -> object:
            raise RuntimeError("boom")

    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(
        "langchain_google_genai.ChatGoogleGenerativeAI",
        FakeLLM,
    )

    extractor = SkillsExtractor()
    result = extractor.extract("Candidate has Python and Flask.")

    assert result == []
