"""Logging helpers for the backend package."""

import os
import sys
from typing import TYPE_CHECKING

from dotenv import load_dotenv
from loguru import logger

# importing Logger type only for static typing so runtime stays lightweight.
if TYPE_CHECKING:
    from loguru import Logger


def setup_logging() -> None:
    """Configure log level from ENV and attach stderr sink."""
    load_dotenv()

    env_name = (os.getenv("ENV") or os.getenv("env") or "").strip().lower()
    level = "INFO" if not env_name else ("DEBUG" if env_name == "development" else "INFO")

    logger.remove()
    logger.add(sys.stderr, level=level, backtrace=False, diagnose=False)


def get_logger(name: str | None = None) -> "Logger":
    """Return the shared logger, optionally bound to a module name."""
    if not name:
        return logger
    return logger.bind(module=name)
