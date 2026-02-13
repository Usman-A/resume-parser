"""PDF parser implementation using PyMuPDF."""

from pathlib import Path
from urllib.parse import unquote

import fitz  # type: ignore[import-untyped]

from resume_parser.domain.interfaces import FileParser
from resume_parser.utils.logging import get_logger


class PDFParser(FileParser):
    """Read PDF resumes and return plain text."""

    def __init__(self) -> None:
        """Set up parser logger."""
        self._logger = get_logger(__name__)

    def validate_path(self, path: Path) -> None:
        """Ensure this parser receives an existing `.pdf` file."""
        self._logger.debug(f"Validating PDF file path: {path}")
        if path.suffix.lower() != ".pdf":
            self._logger.error(f"PDFParser received unsupported file type: {path.suffix}")
            raise ValueError(f"Unsupported file type for PDFParser: {path.suffix}")

        if not path.exists():
            self._logger.error(f"PDFParser file not found: {path}")
            raise FileNotFoundError(f"PDFParser file not found: {path}")

    def get_text(self, path: Path) -> str:
        """Extract text from every page in a PDF file.

        The parser keeps going page-by-page so we can log where failures happen
        if a specific page is malformed.
        """
        self.validate_path(path)
        self._logger.debug(f"Starting PDF parse for file: {path.name}")

        page_text: list[str] = []
        try:
            with fitz.open(path) as document:
                self._logger.debug(f"PDF opened with {len(document)} pages: {path.name}")
                for index, page in enumerate(document):
                    try:
                        text = page.get_text("text").strip()
                        if text:
                            page_text.append(text)
                        mailto_links = self._extract_mailto_links(page)
                        if mailto_links:
                            page_text.extend(mailto_links)
                            self._logger.debug(
                                f"Found {len(mailto_links)} mailto links on page {index + 1}"
                            )
                    except Exception as exc:
                        self._logger.warning(
                            f"Failed to read page {index + 1} from {path.name}: {exc}"
                        )
            parsed = "\n".join(page_text).strip()
            if not parsed:
                self._logger.warning(f"No text extracted from PDF: {path.name}")
            else:
                self._logger.debug(f"Extracted {len(parsed)} characters from PDF: {path.name}")
            return parsed
        except Exception as exc:
            self._logger.exception(f"Failed to parse PDF file {path}: {exc}")
            raise

    def _extract_mailto_links(self, page: fitz.Page) -> list[str]:
        """Extract `mailto:` links from a PDF page if present."""
        mailto_links: list[str] = []
        try:
            for link in page.get_links():
                uri = str(link.get("uri", "")).strip()
                if uri.lower().startswith("mailto:"):
                    mailto_links.append(unquote(uri))
        except Exception as exc:
            self._logger.warning(f"Failed to read PDF links: {exc}")
        return mailto_links
