import json

import pytest

from resume_parser.domain.models import ResumeData
from resume_parser.entrypoints import cli


class FakeFramework:
    """Fake framework for CLI tests."""

    def __init__(self) -> None:
        """Store parse call history."""
        self.calls: list[str] = []

    def parse_resume(self, file_path: str) -> ResumeData:
        """Return fixed ResumeData for CLI output checks."""
        self.calls.append(file_path)
        return ResumeData(name="John Doe", email="john@example.com", skills=["Python"])


def test_cli_parse_resume_prints_json(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Print parsed ResumeData as JSON and return success code."""
    fake_framework = FakeFramework()
    monkeypatch.setattr("resume_parser.entrypoints.cli.build_framework", lambda: fake_framework)

    exit_code = cli.main(["parse", "/tmp/resume.pdf"])
    output = capsys.readouterr().out.strip()

    assert exit_code == 0
    assert json.loads(output) == {
        "name": "John Doe",
        "email": "john@example.com",
        "skills": ["Python"],
    }
    assert fake_framework.calls == ["/tmp/resume.pdf"]
