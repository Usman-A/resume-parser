import pytest

import resume_parser.main as launcher


def test_main_routes_to_api(monkeypatch: pytest.MonkeyPatch) -> None:
    """Run API mode when --api flag is present."""
    calls: list[str] = []

    monkeypatch.setattr(
        "resume_parser.entrypoints.api.main",
        lambda: calls.append("api"),
    )
    monkeypatch.setattr(
        "resume_parser.entrypoints.cli.main",
        lambda _args=None: 0,
    )

    exit_code = launcher.main(["--api"])
    assert exit_code == 0
    assert calls == ["api"]


def test_main_routes_to_cli_by_default(monkeypatch: pytest.MonkeyPatch) -> None:
    """Default mode should forward to CLI entrypoint."""
    monkeypatch.setattr("resume_parser.entrypoints.api.main", lambda: None)
    monkeypatch.setattr(
        "resume_parser.entrypoints.cli.main",
        lambda args=None: 7 if args == ["parse", "resume", "x.pdf"] else 1,
    )

    assert launcher.main(["parse", "resume", "x.pdf"]) == 7
