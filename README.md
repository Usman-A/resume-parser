# Resume Parser
By: Usman Asad
___

This repository contains my submission for the **Resume Parser** take-home assessment. It is broken down into two main components: the [**`/backend`**](./backend), which is the actual parser as defined in the assignment spec, and [**`/web`**](./web), which is a web application to facilitate easy use of the parser.

## AI Usage Disclosure

Per the take-home guidelines, AI tools were used during development as an assistive tool (mainly for speeding up scaffolding and some unit test generation). The architecture, implementation decisions, debugging, refactoring, and final validation were driven and completed by me.

## Running the Project

The entire stack can be spun up using `docker compose up`.

When running with Docker Compose:
- Web UI: `http://localhost:3000` (or `http://127.0.0.1:3000`)
- API: `http://localhost:8000` (or `http://127.0.0.1:8000`)

To run the backend only, there is a [**`Dockerfile`**](./backend/Dockerfile) within the [**`/backend`**](./backend) directory.

> **Note:** Running it using Docker will spin up the Web API. To use the CLI, you need to install the dependencies and run it locally.

### Manual Setup (using `uv`)

You can also manually run the project by installing dependencies locally. I opted for a modern Python package manager called [**`uv`**](https://docs.astral.sh/uv/)/ it's built with Rust, extremely fast, and has been very clean to work with.

#### 1. Install `uv`

*   **macOS/Linux:**
    ```bash
    curl -LsSf https://astral.sh/uv/install.sh | sh
    ```
*   **Windows:**
    ```powershell
    powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
    ```

For other installation methods, see the [official uv documentation](https://docs.astral.sh/uv/getting-started/installation/).

#### 2. Install Dependencies

Once `uv` is installed, you can set up the backend:

```bash
cd backend
uv sync
```

For detailed instructions on running the CLI or the standalone API, please refer to the [**Backend README**](./backend/README.md).

## Contributing

We use `uv`, `mypy` and `ruff`. Please ensure you run linting and type checks before making commits:

```bash
cd backend
uv run ruff check .
uv run mypy src tests
```
