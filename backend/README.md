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
```

### 2. Install Dependencies
Ensure you have `uv` installed, then run:
```bash
uv sync
```

## Usage

### Command Line Interface (CLI)
To quickly parse a resume from your terminal and get a JSON output:
```bash
# Syntax: uv run python -m resume_parser.entrypoints.cli parse resume <file_path>
uv run python -m resume_parser.entrypoints.cli parse resume ../inputs/resume.pdf
```

### Web API
To start the Flask server for application integration or web access:
```bash
uv run python -m resume_parser.entrypoints.api
```
The API will be available at `http://localhost:8000`.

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
