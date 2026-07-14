"""Shared fixtures for API layer tests.

Most tests inject fakes via `app.dependency_overrides` (Part L) instead of
running a real evaluation — fast, isolated, and exactly the pattern
FastAPI recommends. A handful of true end-to-end tests instead `chdir`
into an isolated `tmp_path` seeded with a fake task/prompt/dataset, the
same discipline `tests/pipeline/conftest.py` already established: no test
in this suite ever touches the real repository's `prompts/`,
`golden_dataset/`, or `artifacts/` directories.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from tests.pipeline.conftest import (  # noqa: F401  (re-exported fixtures)
    artifact_repository,
    evaluation_runner,
    prompt_loader,
)
from tests.storage.conftest import database, store  # noqa: F401  (re-exported fixtures)
from veris.api.app import create_app
from veris.api.config import APISettings


@pytest.fixture
def api_settings(tmp_path: Path) -> APISettings:
    """Minimal `APISettings` pointed at an isolated, `tmp_path`-based SQLite database."""
    return APISettings(database_url=f"sqlite:///{tmp_path / 'veris.db'}")


@pytest.fixture
def app(api_settings: APISettings) -> FastAPI:
    """A fresh `FastAPI` app instance for each test — no shared global state between tests."""
    return create_app(api_settings)


@pytest.fixture
def client(app: FastAPI) -> TestClient:
    """A `TestClient` bound to the fresh app instance."""
    return TestClient(app)
