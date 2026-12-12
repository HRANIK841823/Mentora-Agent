
# ---------- Stage 1: Build dependencies ----------
FROM python:3.12-slim AS builder

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

WORKDIR /app

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never

# Copy dependency files
COPY pyproject.toml uv.lock ./

# Install production dependencies using Python 3.12
RUN uv sync --frozen --no-install-project --no-dev \
    --python /usr/local/bin/python3.12


# ---------- Stage 2: Runtime ----------
FROM python:3.12-slim AS runtime

# Create non-root user
RUN groupadd --system app && \
    useradd --system --gid app --create-home app

WORKDIR /app

# Copy virtual environment
COPY --from=builder --chown=app:app /app/.venv /app/.venv

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH="/app"

# Copy application
COPY --chown=app:app app/ ./app/
#alembic files
COPY --chown=app:app alembic/ ./alembic/
COPY --chown=app:app alembic.ini ./

USER app

EXPOSE 8000

# Start FastAPI
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
