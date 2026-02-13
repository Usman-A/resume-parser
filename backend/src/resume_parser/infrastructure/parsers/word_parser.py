"""Word parser implementation."""

import subprocess
from pathlib import Path

from docx import Document

from resume_parser.domain.interfaces import FileParser
from resume_parser.utils.logging import get_logger


class WordParser(FileParser):
    """Reads `.docx` and `.doc` resumes."""

    def __init__(self) -> None:
        """Set up parser logger."""
        self._logger = get_logger(__name__)

    def validate_path(self, path: Path) -> None:
        """Ensure this parser receives an existing Word file."""
        if path.suffix.lower() not in {".docx", ".doc"}:
            self._logger.error(f"WordParser received unsupported file type: {path.suffix}")
            raise ValueError(f"Unsupported file type for WordParser: {path.suffix}")

        if not path.exists():
            self._logger.error(f"WordParser file not found: {path}")
            raise FileNotFoundError(f"WordParser file not found: {path}")

    def get_text(self, path: Path) -> str:
        """Extract text from a DOCX or DOC file."""
        self.validate_path(path)
        suffix = path.suffix.lower()
        if suffix == ".doc":
            return self._get_text_doc(path)

        return self._get_text_docx(path)

    def _get_text_docx(self, path: Path) -> str:
        """Extract paragraph text from a DOCX file."""
        paragraphs: list[str] = []
        try:
            document = Document(str(path))
            for index, paragraph in enumerate(document.paragraphs):
                try:
                    text = paragraph.text.strip()
                    if text:
                        paragraphs.append(text)
                except Exception as exc:
                    self._logger.warning(
                        f"Failed to read paragraph {index + 1} from {path.name}: {exc}"
                    )
            parsed = "\n".join(paragraphs).strip()
            if not parsed:
                self._logger.warning(f"No text extracted from DOCX: {path.name}")
            return parsed
        except Exception as exc:
            self._logger.exception(f"Failed to parse DOCX file {path}: {exc}")
            raise

    def _get_text_doc(self, path: Path) -> str:
        """Extract text from a legacy DOC file using antiword."""
        try:
            result = subprocess.run(
                ["antiword", str(path)],
                capture_output=True,
                text=True,
                check=False,
            )
        except FileNotFoundError as exc:
            message = "antiword is required to parse .doc files but was not found in PATH"
            self._logger.error(message)
            raise RuntimeError(message) from exc
        except Exception as exc:
            self._logger.exception(f"Failed to parse DOC file {path}: {exc}")
            raise

        if result.returncode != 0:
            details = result.stderr.strip() or result.stdout.strip() or "unknown antiword error"
            self._logger.error(f"antiword failed for {path.name}: {details}")
            raise RuntimeError(f"Failed to parse DOC file {path}: {details}")

        parsed = result.stdout.strip()
        if not parsed:
            self._logger.warning(f"No text extracted from DOC: {path.name}")
        return parsed
