import pytest

from resume_parser.infrastructure.extractors.skills_extractor import SkillsExtractor, SkillsResponse


def _reset_cooldown() -> None:
    SkillsExtractor._cooldown_until = 0.0


def test_extract_returns_empty_list_for_empty_text() -> None:
    """Return empty list when input resume text is empty."""
    _reset_cooldown()
    extractor = SkillsExtractor()
    assert extractor.extract("   ") == []


def test_extract_returns_empty_list_when_api_key_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    """Return empty list when GEMINI_API_KEY is not configured."""
    _reset_cooldown()
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    extractor = SkillsExtractor()
    assert extractor.extract("Python Flask Docker") == []


def test_extract_deduplicates_skills_from_structured_response(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Keep unique skills from structured Gemini response."""
    _reset_cooldown()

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
    _reset_cooldown()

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
    _reset_cooldown()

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
    _reset_cooldown()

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


def test_extract_uses_model_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """Use GEMINI_MODEL when no model is provided explicitly."""
    _reset_cooldown()
    captured_model: dict[str, str] = {}

    class FakeStructuredLLM:
        def invoke(self, _prompt: str) -> SkillsResponse:
            return SkillsResponse(skills={"Python"})

    class FakeLLM:
        def __init__(self, **kwargs: object) -> None:
            captured_model["name"] = str(kwargs["model"])

        def with_structured_output(self, _schema: type[SkillsResponse]) -> FakeStructuredLLM:
            return FakeStructuredLLM()

    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-2.0-flash")
    monkeypatch.setattr("langchain_google_genai.ChatGoogleGenerativeAI", FakeLLM)

    extractor = SkillsExtractor()
    result = extractor.extract("Candidate has Python")

    assert result == ["Python"]
    assert captured_model["name"] == "gemini-2.0-flash"


def test_extract_skips_call_while_cooldown_active(monkeypatch: pytest.MonkeyPatch) -> None:
    """Skip LLM call when cooldown window is active."""
    _reset_cooldown()
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    extractor = SkillsExtractor()
    SkillsExtractor._cooldown_until = 9999999999.0
    assert extractor.extract("Python Flask Docker") == []
    _reset_cooldown()


def test_extract_handles_model_not_found_error(monkeypatch: pytest.MonkeyPatch) -> None:
    """Return empty list when Gemini model is unavailable."""
    _reset_cooldown()

    class FakeLLM:
        def __init__(self, **_kwargs: object) -> None:
            pass

        def with_structured_output(self, _schema: type[SkillsResponse]) -> "FakeLLM":
            return self

        def invoke(self, _prompt: str) -> object:
            raise RuntimeError("NOT_FOUND model is not found")

    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setattr("langchain_google_genai.ChatGoogleGenerativeAI", FakeLLM)

    extractor = SkillsExtractor()
    assert extractor.extract("Python Flask Docker") == []


def test_extract_sets_cooldown_for_quota_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    """Set cooldown when quota/rate-limit response occurs."""
    _reset_cooldown()

    class FakeLLM:
        def __init__(self, **_kwargs: object) -> None:
            pass

        def with_structured_output(self, _schema: type[SkillsResponse]) -> "FakeLLM":
            return self

        def invoke(self, _prompt: str) -> object:
            raise RuntimeError("RESOURCE_EXHAUSTED quota exceeded")

    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setattr("langchain_google_genai.ChatGoogleGenerativeAI", FakeLLM)

    extractor = SkillsExtractor()
    assert extractor.extract("Python Flask Docker") == []
    assert extractor._cooldown_remaining_seconds() >= 0
    _reset_cooldown()


def test_truncate_text_limits_large_input(monkeypatch: pytest.MonkeyPatch) -> None:
    """Truncate prompt text to configured max length."""
    _reset_cooldown()
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("GEMINI_MAX_INPUT_CHARS", "10")
    extractor = SkillsExtractor()
    assert extractor._truncate_text("x" * 20) == "x" * 10
