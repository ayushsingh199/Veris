# syntax=docker/dockerfile:1

FROM python:3.11-slim AS base
COPY --from=ghcr.io/astral-sh/uv:0.6.14 /uv /uvx /bin/

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# ---------------------------------------------------------------------------
# builder: resolve and install dependencies into a project-local virtualenv
# ---------------------------------------------------------------------------
FROM base AS builder

COPY pyproject.toml uv.lock README.md ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --no-install-project

COPY src ./src
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev

# ---------------------------------------------------------------------------
# runtime: copy the built virtualenv into a lean, non-root image
# ---------------------------------------------------------------------------
FROM python:3.11-slim AS runtime

RUN groupadd --system app && useradd --system --gid app --home /app app

WORKDIR /app
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1

COPY --from=builder --chown=app:app /app/.venv ./.venv
COPY --chown=app:app src ./src

USER app

CMD ["python", "-c", "import model_regression_system as m; print(m.__version__)"]
