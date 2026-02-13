from io import BytesIO

from flask.testing import FlaskClient

from resume_parser.domain.exceptions import UnsupportedFileTypeError
from resume_parser.domain.models import ResumeData
from resume_parser.entrypoints.api import create_app


class FakeFramework:
    """Fake framework object for API tests."""

    def __init__(self, result: ResumeData | None = None, raises: Exception | None = None) -> None:
        """Store parse behavior for test requests."""
        self._result = result or ResumeData(name="John Doe", email="john@example.com", skills=[])
        self._raises = raises
        self.calls: list[str] = []

    def parse_resume(self, file_path: str) -> ResumeData:
        """Return configured result or raise configured exception."""
        self.calls.append(file_path)
        if self._raises is not None:
            raise self._raises
        return self._result


def test_health_endpoint() -> None:
    """Return health status payload."""
    app = create_app(framework=FakeFramework())
    client: FlaskClient = app.test_client()
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json == {"ok": True}


def test_parse_endpoint_returns_resume_json() -> None:
    """Parse endpoint returns serialized ResumeData."""
    framework = FakeFramework(
        result=ResumeData(name="Jane", email="jane@example.com", skills=["Py"])
    )
    app = create_app(framework=framework)
    client: FlaskClient = app.test_client()
    response = client.post(
        "/parse",
        data={"file": (BytesIO(b"%PDF-1.7"), "resume.pdf")},
        content_type="multipart/form-data",
    )

    assert response.status_code == 200
    assert response.json == {"name": "Jane", "email": "jane@example.com", "skills": ["Py"]}
    assert len(framework.calls) == 1
    assert framework.calls[0].endswith(".pdf")


def test_parse_endpoint_validates_missing_file_upload() -> None:
    """Reject requests without multipart file upload."""
    app = create_app(framework=FakeFramework())
    client: FlaskClient = app.test_client()
    response = client.post("/parse", json={})
    assert response.status_code == 400
    assert response.json == {"error": "multipart file upload is required"}


def test_parse_endpoint_maps_not_found_error() -> None:
    """Map file-not-found errors to HTTP 404."""
    app = create_app(framework=FakeFramework(raises=FileNotFoundError("missing file")))
    client: FlaskClient = app.test_client()
    response = client.post(
        "/parse",
        data={"file": (BytesIO(b"%PDF-1.7"), "resume.pdf")},
        content_type="multipart/form-data",
    )
    assert response.status_code == 404
    assert response.json == {"error": "missing file"}


def test_parse_endpoint_maps_unsupported_type_error() -> None:
    """Map unsupported type errors to HTTP 400."""
    app = create_app(
        framework=FakeFramework(
            raises=UnsupportedFileTypeError("Unsupported resume file type: .txt")
        )
    )
    client: FlaskClient = app.test_client()
    response = client.post(
        "/parse",
        data={"file": (BytesIO(b"%PDF-1.7"), "resume.pdf")},
        content_type="multipart/form-data",
    )
    assert response.status_code == 400
    assert response.json == {"error": "Unsupported resume file type: .txt"}


def test_parse_endpoint_maps_unexpected_error() -> None:
    """Map unexpected parse errors to HTTP 500."""
    app = create_app(framework=FakeFramework(raises=RuntimeError("boom")))
    client: FlaskClient = app.test_client()
    response = client.post(
        "/parse",
        data={"file": (BytesIO(b"%PDF-1.7"), "resume.pdf")},
        content_type="multipart/form-data",
    )
    assert response.status_code == 500
    assert response.json == {"error": "internal server error"}


def test_parse_endpoint_accepts_pdf_upload() -> None:
    """Accept multipart upload and parse saved temporary file."""
    framework = FakeFramework(
        result=ResumeData(name="Upload User", email="upload@example.com", skills=["Python"])
    )
    app = create_app(framework=framework)
    client: FlaskClient = app.test_client()

    response = client.post(
        "/parse",
        data={"file": (BytesIO(b"%PDF-1.7 content"), "resume.pdf")},
        content_type="multipart/form-data",
    )

    assert response.status_code == 200
    assert response.json == {
        "name": "Upload User",
        "email": "upload@example.com",
        "skills": ["Python"],
    }
    assert len(framework.calls) == 1
    assert framework.calls[0].endswith(".pdf")


def test_parse_endpoint_rejects_unsupported_upload_extension() -> None:
    """Reject uploads with unsupported file extension."""
    app = create_app(framework=FakeFramework())
    client: FlaskClient = app.test_client()

    response = client.post(
        "/parse",
        data={"file": (BytesIO(b"plain text"), "resume.txt")},
        content_type="multipart/form-data",
    )

    assert response.status_code == 400
    assert response.json == {"error": "Only .pdf, .doc, and .docx files are supported"}
