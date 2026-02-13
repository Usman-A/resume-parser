# Resume Parser Backend

This is the core parsing engine for the Resume Parser project. It is designed to be a production-grade, pluggable framework that can be used either as a command-line tool or as a web API.

## Design Philosophy

The backend is built with accessibility and flexibility in mind:
- **CLI Access:** For anyone who wants a quick, local way to parse resumes without spinning up a full web stack.
- **App Integration:** A Flask-based API allows it to be easily integrated into larger applications or exposed as a microservice.

## Tech Stack
- **Language:** Python 3.12+
- **Package Manager:** [`uv`](https://docs.astral.sh/uv/)
- **AI Engine:** Google Gemini (via `google-generativeai`)
- **Data Validation:** `Pydantic`
- **Logging:** `Loguru`
- **Parsing:** `pypdf`, `python-docx`
- **Testing/Linting:** `pytest`, `ruff`, `mypy`

## Setup

### 1. Environment Variables
Create a `.env` file in this directory with your Google API Key:
```env
GEMINI_API_KEY=your_api_key_here
GEMINI_MODEL=gemini-2.5-flash-lite
GEMINI_MAX_INPUT_CHARS=4000
GEMINI_COOLDOWN_SECONDS_ON_429=120
ENV=development
PORT=8000
```

### 2. Install Dependencies
Ensure you have `uv` installed, then run:
```bash
uv sync
```

## Usage

Recommended: run the full app stack (backend + web) with the root Docker Compose file:
```bash
docker compose -f ../docker-compose.yml up --build
```

### Command Line Interface (CLI)
To quickly parse a resume from your terminal and get a JSON output:
```bash
# Syntax: uv run python -m resume_parser.entrypoints.cli parse <file_path>
uv run python -m resume_parser.entrypoints.cli parse ../inputs/resume.pdf
```

You can also use the unified backend entrypoint:
```bash
uv run python -m resume_parser.main parse ../inputs/resume.pdf
```

### Web API
To start the Flask server for application integration or web access:
```bash
uv run python -m resume_parser.main --api
```
The API will be available at `http://localhost:8000`.

### API Endpoints
- `GET /health` -> `{"ok": true}`
- `POST /parse` (multipart upload, form field name: `file`)
- Supported upload types: `.pdf`, `.doc`, `.docx`

Example:
```bash
curl -X POST http://localhost:8000/parse -F "file=@../inputs/resume.pdf"
```

## Quality Control
Run these commands to ensure code quality:
```bash
# Linting & Formatting
uv run ruff check .

# Static Type Checking
uv run mypy src tests

# Running Tests
uv run pytest
```

For coverage:
```bash
uv run pytest --cov=src/resume_parser --cov-report=term-missing --cov-report=html
```

## Future Improvement
We can add an abstraction around the LLM provider with an abstract class such as `LLM`
that exposes a method like `prompt(...)`.

That would let `SkillsExtractor` depend on the interface instead of a specific SDK, so we
can switch implementations (Gemini/OpenAI/local model) with minimal code changes.
