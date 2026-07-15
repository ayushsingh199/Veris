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

# Populated at build time via `docker build --build-arg GIT_SHA=... --build-arg
# BUILD_TIMESTAMP=...` (the CI workflow does this); `veris.release` reads the
# resulting env vars, falling back to `unknown`/local git detection when unset.
ARG GIT_SHA=unknown
ARG BUILD_TIMESTAMP=unknown

RUN groupadd --system app && useradd --system --gid app --home /app app

# gosu: lets the entrypoint start as root (needed to fix ownership of a
# platform-mounted persistent disk — see docker-entrypoint.sh), then drop
# to the unprivileged `app` user to actually run the server, forwarding
# signals correctly (unlike su/sudo).
RUN apt-get update && apt-get install -y --no-install-recommends gosu \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    VERIS_GIT_SHA=${GIT_SHA} \
    VERIS_BUILD_TIMESTAMP=${BUILD_TIMESTAMP}

COPY --from=builder --chown=app:app /app/.venv ./.venv
COPY --chown=app:app src ./src
COPY --chmod=755 docker-entrypoint.sh /usr/local/bin/docker-entrypoint.sh

RUN mkdir -p /app/data /app/reports && chown app:app /app/data /app/reports

# Deliberately no USER directive here: the container starts as root so
# docker-entrypoint.sh can fix volume/disk ownership, then execs into the
# `app` user itself via gosu before the actual server process starts —
# the server never runs with root privileges.
# Not strictly required by every platform (Render, for example, injects its
# own PORT and expects the container to listen on it — see `veris serve`'s
# --port default), but EXPOSE documents the conventional default port for
# `docker run`/docker-compose, where PORT is left unset.
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import os, urllib.request as u; u.urlopen('http://localhost:' + os.environ.get('PORT', '8000') + '/api/v1/health', timeout=3)" || exit 1

ENTRYPOINT ["docker-entrypoint.sh"]
CMD ["veris", "serve", "--host", "0.0.0.0"]
