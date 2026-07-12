# Model Regression System

A production-quality **Model Regression Detection System**.

> **Status:** Phase 1 — project foundation. This repository currently
> contains only infrastructure (tooling, configuration, CI, container
> setup). No business logic has been implemented yet.

## Requirements

- Python 3.11
- [uv](https://docs.astral.sh/uv/) for dependency and environment management
- Docker + Docker Compose (optional, for containerized runs)

## Getting started

```bash
# Install Python 3.11 and sync dependencies into a local .venv
uv python install 3.11
uv sync

# Copy environment defaults and adjust as needed
cp .env.example .env
```

## Development workflow

All common tasks are available via the `Makefile`:

```bash
make install     # Install dependencies
make lint        # Ruff + Black (check mode)
make format      # Ruff + Black (auto-fix)
make typecheck   # mypy static analysis
make test        # pytest with coverage
make check       # lint + typecheck + test
```

Enable pre-commit hooks once, after `make install`:

```bash
uv run pre-commit install
```

## Configuration

Runtime configuration is environment-variable driven, defined in
[`src/model_regression_system/config.py`](src/model_regression_system/config.py)
via `pydantic-settings`. All variables use the `MRS_` prefix. See
[`.env.example`](.env.example) for the full list of supported variables.

## Logging

Logging is configured centrally in
[`src/model_regression_system/logging_config.py`](src/model_regression_system/logging_config.py).
Call `configure_logging()` once at process start-up. Output format
(`console` or `json`) and level are controlled via `MRS_LOG_FORMAT` and
`MRS_LOG_LEVEL`.

## Project structure

```
.
├── src/model_regression_system/  # Application package
├── tests/                        # Test suite (mirrors src/ layout)
├── .github/workflows/ci.yml      # Lint + test CI pipeline
├── Dockerfile                    # Multi-stage, uv-based image
├── docker-compose.yml            # Local container orchestration
├── pyproject.toml                # Dependencies + tool configuration
└── Makefile                      # Common developer commands
```

## Docker

```bash
make docker-build
make docker-up
```

## Tooling

| Tool    | Purpose                          |
|---------|-----------------------------------|
| ruff    | Linting + import sorting          |
| black   | Code formatting                   |
| mypy    | Static type checking (strict)     |
| pytest  | Testing, with coverage reporting  |

## CI

GitHub Actions (`.github/workflows/ci.yml`) runs linting and tests on
every push and pull request to `main`. Deployment is out of scope for
this phase.
