"""Core interfaces/abstract classes used throughout the project for parsing and field extraction."""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import TypeVar

ExtractedValueT = TypeVar("ExtractedValueT")


class FileParser(ABC):
    """Abstract parser for extracting raw text from a resume file."""

    @abstractmethod
    def validate_path(self, path: Path) -> None:
        """Validate parser-specific file constraints before parsing."""

    @abstractmethod
    def get_text(self, path: Path) -> str:
        """Extract plain text from a supported file."""


class FileParserFactory(ABC):
    """Abstract factory that returns a parser for a file path."""

    @abstractmethod
    def create(self, path: Path) -> FileParser:
        """Build the right parser for the given file path."""


class FieldExtractor[ExtractedValueT](ABC):
    """Abstract strategy for extracting one field from resume text."""

    @abstractmethod
    def extract(self, text: str) -> ExtractedValueT:
        """Extract one field value from the provided text."""
