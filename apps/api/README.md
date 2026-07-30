# SentinelOps API

The SentinelOps backend is a FastAPI application running on Python 3.12.

## Prerequisites

- Install [`uv`](https://docs.astral.sh/uv/)

`uv` downloads the required Python version and creates an isolated virtual
environment automatically.

## Install dependencies

```bash
uv sync
```

## Run the development server

```bash
uv run fastapi dev src/sentinelops_api/main.py
```

The API is then available at <http://127.0.0.1:8000>. FastAPI's interactive API
documentation is available at <http://127.0.0.1:8000/docs>.

## Run quality checks

```bash
uv run ruff check .
uv run ruff format --check .
uv run pytest
```

## Current endpoint

### `GET /health`

Returns a small readiness response that confirms the API process can receive
HTTP requests.

```json
{
  "status": "ok",
  "service": "sentinelops-api",
  "version": "0.1.0"
}
```

