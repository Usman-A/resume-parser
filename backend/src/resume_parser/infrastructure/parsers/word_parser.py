"""Word parser implementation."""

import subprocess
from pathlib import Path
from urllib.parse import unquote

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
        self._logger.debug(f"Validating Word file path: {path}")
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
        self._logger.debug(f"Dispatching Word parse for suffix '{suffix}'")
        if suffix == ".doc":
            return self._get_text_doc(path)

        return self._get_text_docx(path)

    def _get_text_docx(self, path: Path) -> str:
        """Extract paragraph text from a DOCX file."""
        paragraphs: list[str] = []
        try:
            document = Document(str(path))
            self._logger.debug(
                f"DOCX loaded with {len(document.paragraphs)} paragraphs: {path.name}"
            )
            for index, paragraph in enumerate(document.paragraphs):
                try:
                    text = paragraph.text.strip()
                    if text:
                        paragraphs.append(text)
                except Exception as exc:
                    self._logger.warning(
                        f"Failed to read paragraph {index + 1} from {path.name}: {exc}"
                    )
            table_lines = self._extract_table_text_docx(document)
            if table_lines:
                paragraphs.extend(table_lines)
                self._logger.debug(
                    f"Found {len(table_lines)} non-empty table lines in DOCX: {path.name}"
                )
            header_footer_lines = self._extract_header_footer_text_docx(document)
            if header_footer_lines:
                paragraphs.extend(header_footer_lines)
                self._logger.debug(
                    "Found "
                    f"{len(header_footer_lines)} non-empty header/footer lines in DOCX: "
                    f"{path.name}"
                )
            mailto_links = self._extract_mailto_links_docx(document)
            if mailto_links:
                paragraphs.extend(mailto_links)
                self._logger.debug(
                    f"Found {len(mailto_links)} mailto links in DOCX: {path.name}"
                )
            parsed = "\n".join(paragraphs).strip()
            if not parsed:
                self._logger.warning(f"No text extracted from DOCX: {path.name}")
            else:
                self._logger.debug(f"Extracted {len(parsed)} characters from DOCX: {path.name}")
            return parsed
        except Exception as exc:
            self._logger.exception(f"Failed to parse DOCX file {path}: {exc}")
            raise

    def _get_text_doc(self, path: Path) -> str:
        """Extract text from a legacy DOC file using antiword."""
        try:
            self._logger.debug(f"Running antiword for DOC file: {path.name}")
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
        else:
            self._logger.debug(f"Extracted {len(parsed)} characters from DOC: {path.name}")
        return parsed

    def _extract_mailto_links_docx(self, document: object) -> list[str]:
        """Extract `mailto:` links from DOCX hyperlink relationships."""
        links: list[str] = []
        seen: set[str] = set()
        try:
            parts: list[object] = []
            main_part = getattr(document, "part", None)
            if main_part is not None:
                parts.append(main_part)

            for section in getattr(document, "sections", []):
                for container_name in ("header", "footer"):
                    container = getattr(section, container_name, None)
                    part = getattr(container, "part", None)
                    if part is not None:
                        parts.append(part)

            for part in parts:
                rels = getattr(part, "rels", None)
                if rels is None:
                    continue
                for rel in rels.values():
                    reltype = str(getattr(rel, "reltype", ""))
                    target_ref = str(getattr(rel, "target_ref", "")).strip()
                    if not (
                        reltype.endswith("/hyperlink")
                        and target_ref.lower().startswith("mailto:")
                    ):
                        continue
                    normalized = unquote(target_ref)
                    if normalized in seen:
                        continue
                    seen.add(normalized)
                    links.append(normalized)
        except Exception as exc:
            self._logger.warning(f"Failed to read DOCX links: {exc}")
        return links

    def _extract_table_text_docx(self, document: object) -> list[str]:
        """Extract non-empty text from DOCX table cells."""
        lines: list[str] = []
        try:
            for table in getattr(document, "tables", []):
                for row in getattr(table, "rows", []):
                    for cell in getattr(row, "cells", []):
                        text = " ".join(str(getattr(cell, "text", "")).split()).strip()
                        if text:
                            lines.append(text)
        except Exception as exc:
            self._logger.warning(f"Failed to read DOCX tables: {exc}")
        return lines

    def _extract_header_footer_text_docx(self, document: object) -> list[str]:
        """Extract non-empty text from DOCX headers and footers."""
        lines: list[str] = []
        try:
            for section in getattr(document, "sections", []):
                for container_name in ("header", "footer"):
                    container = getattr(section, container_name, None)
                    if container is None:
                        continue
                    for paragraph in getattr(container, "paragraphs", []):
                        text = " ".join(str(getattr(paragraph, "text", "")).split()).strip()
                        if text:
                            lines.append(text)
        except Exception as exc:
            self._logger.warning(f"Failed to read DOCX headers/footers: {exc}")
        return lines
