FROM python:3.13-slim AS builder
COPY --from=ghcr.io/astral-sh/uv:0.10.8 /uv /bin/
WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_NO_DEV=1
COPY pyproject.toml uv.lock README.md ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-install-project --no-dev
COPY backend/app/ ./backend/app/
RUN --mount=type=cache,target=/root/.cache/uv uv sync --locked --no-dev
COPY frontend/ ./frontend/

FROM python:3.13-slim AS runtime
WORKDIR /app
RUN groupadd --system appuser \
    && useradd --system --gid appuser --create-home appuser \
    && install -d -o appuser -g appuser /app/data
COPY --from=builder /app /app
ENV PYTHONPATH=/app PATH="/app/.venv/bin:$PATH" PYTHONDONTWRITEBYTECODE=1
USER appuser
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import httpx; httpx.get('http://127.0.0.1:8000/health',trust_env=False).raise_for_status()"
CMD ["uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8000"]
