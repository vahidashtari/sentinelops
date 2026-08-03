FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.12.0 /uv /uvx /bin/

WORKDIR /app

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_NO_DEV=1

COPY pyproject.toml uv.lock README.md alembic.ini ./
RUN uv sync --frozen --no-install-project

COPY migrations ./migrations
COPY src ./src
RUN uv sync --locked --no-editable

RUN groupadd --gid 10001 sentinelops \
    && useradd --uid 10001 --gid sentinelops --home-dir /app \
        --shell /usr/sbin/nologin sentinelops \
    && chown -R sentinelops:sentinelops /app

USER sentinelops

EXPOSE 8000

CMD ["fastapi", "run", "src/sentinelops_api/main.py", "--host", "0.0.0.0", "--port", "8000"]
