from typing import Any, cast

import pytest

import resume_parser.utils.logging as logging_utils


class FakeLoguruLogger:
    """Minimal logger double for setup/get logger tests."""

    def __init__(self) -> None:
        """Initialize captured logger state."""
        self.removed = False
        self.add_calls: list[tuple[object, str, bool, bool]] = []
        self.bind_calls: list[dict[str, str]] = []

    def remove(self) -> None:
        """Record sink removal call."""
        self.removed = True

    def add(self, sink: object, level: str, backtrace: bool, diagnose: bool) -> None:
        """Record sink add call with options."""
        self.add_calls.append((sink, level, backtrace, diagnose))

    def bind(self, **kwargs: str) -> "FakeLoguruLogger":
        """Record bind call and return self."""
        self.bind_calls.append(kwargs)
        return self


def test_setup_logging_uses_debug_level_for_development(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Use DEBUG when ENV is development."""
    fake_logger = FakeLoguruLogger()
    monkeypatch.setattr(logging_utils, "logger", fake_logger)
    monkeypatch.setattr(logging_utils, "load_dotenv", lambda: None)
    monkeypatch.setenv("ENV", "development")

    logging_utils.setup_logging()

    assert fake_logger.removed is True
    assert fake_logger.add_calls
    _sink, level, backtrace, diagnose = fake_logger.add_calls[-1]
    assert level == "DEBUG"
    assert backtrace is False
    assert diagnose is False


def test_setup_logging_uses_info_for_non_development(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Use INFO when ENV is not development."""
    fake_logger = FakeLoguruLogger()
    monkeypatch.setattr(logging_utils, "logger", fake_logger)
    monkeypatch.setattr(logging_utils, "load_dotenv", lambda: None)
    monkeypatch.setenv("ENV", "production")

    logging_utils.setup_logging()

    _sink, level, _backtrace, _diagnose = fake_logger.add_calls[-1]
    assert level == "INFO"


def test_get_logger_returns_root_logger_when_name_missing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Return the shared logger object when no name is provided."""
    fake_logger = FakeLoguruLogger()
    monkeypatch.setattr(logging_utils, "logger", fake_logger)

    returned = logging_utils.get_logger()

    assert cast(Any, returned) is fake_logger


def test_get_logger_binds_module_name(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Bind logger with module context when a name is provided."""
    fake_logger = FakeLoguruLogger()
    monkeypatch.setattr(logging_utils, "logger", fake_logger)

    returned = logging_utils.get_logger("resume_parser.test")

    assert cast(Any, returned) is fake_logger
    assert fake_logger.bind_calls[-1] == {"module": "resume_parser.test"}
