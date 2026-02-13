"""Flask API entrypoint.

Flask is used as the api server, primarily because it is light weight and easy to get setup.
"""

import os
import tempfile
from http import HTTPStatus
from pathlib import Path
from typing import Protocol

from flask import Flask, jsonify, request
from flask.typing import ResponseReturnValue

from resume_parser.domain.exceptions import UnsupportedFileTypeError
from resume_parser.domain.models import ResumeData
from resume_parser.entrypoints.bootstrap import build_framework
from resume_parser.utils.logging import get_logger, setup_logging


class FrameworkLike(Protocol):
    """Protocol for framework dependency used by API routes."""

    def parse_resume(self, file_path: str) -> ResumeData:
        """Parse resume file path and return structured result."""


def create_app(framework: FrameworkLike | None = None) -> Flask:
    """Create and configure the Flask application."""
    app = Flask(__name__)
    parser_framework = framework or build_framework()
    logger = get_logger(__name__)
    logger.debug("Flask app created with parser framework dependency")

    @app.get("/health")
    def health() -> tuple[dict[str, bool], int]:
        """Basic health endpoint for runtime checks."""
        return {"ok": True}, HTTPStatus.OK

    @app.post("/parse")
    def parse_resume() -> ResponseReturnValue:
        """Parse resume from multipart file upload."""
        temp_path: Path | None = None

        uploaded_file = request.files.get("file")
        if uploaded_file is None:
            logger.debug("Rejected parse request without multipart file")
            return jsonify({"error": "multipart file upload is required"}), HTTPStatus.BAD_REQUEST

        original_name = uploaded_file.filename or ""
        suffix = Path(original_name).suffix.lower()
        logger.debug(
            f"Received parse upload: filename='{original_name or '<empty>'}', suffix='{suffix}'"
        )
        allowed_suffixes = {".pdf", ".doc", ".docx"}
        if suffix not in allowed_suffixes:
            logger.debug(f"Rejected upload with unsupported suffix: {suffix}")
            return (
                jsonify({"error": "Only .pdf, .doc, and .docx files are supported"}),
                HTTPStatus.BAD_REQUEST,
            )

        file_path: str
        try:
            with tempfile.NamedTemporaryFile(
                delete=False,
                suffix=suffix,
            ) as temp_file:
                uploaded_file.save(temp_file)
                temp_path = Path(temp_file.name)
                file_path = str(temp_path)
                logger.debug(f"Saved uploaded file to temp path: {file_path}")
        except Exception as exc:
            logger.exception(f"Failed to persist uploaded file: {exc}")
            return jsonify({"error": "failed to read uploaded file"}), HTTPStatus.BAD_REQUEST

        try:
            result = parser_framework.parse_resume(file_path)
            logger.debug("Resume parse completed successfully; returning JSON response")
            return jsonify(result.to_dict()), HTTPStatus.OK
        except FileNotFoundError as exc:
            logger.warning(f"Resume file not found via API: {file_path}")
            return jsonify({"error": str(exc)}), HTTPStatus.NOT_FOUND
        except UnsupportedFileTypeError as exc:
            logger.warning(f"Unsupported file type via API: {file_path}")
            return jsonify({"error": str(exc)}), HTTPStatus.BAD_REQUEST
        except Exception as exc:
            logger.exception(f"Unexpected API parse failure: {exc}")
            return jsonify({"error": "internal server error"}), HTTPStatus.INTERNAL_SERVER_ERROR
        finally:
            if temp_path is not None:
                try:
                    temp_path.unlink(missing_ok=True)
                    logger.debug(f"Cleaned up temp upload file: {temp_path}")
                except Exception as exc:
                    logger.warning(f"Failed to clean up temp upload file: {exc}")

    return app


def main() -> None:
    """Run the Flask app server."""
    setup_logging()
    logger = get_logger(__name__)
    port = int(os.getenv("PORT", "8000"))
    logger.info(f"Starting Flask API server on 0.0.0.0:{port}")
    app = create_app()
    app.run(host="0.0.0.0", port=port)


if __name__ == "__main__":
    main()
