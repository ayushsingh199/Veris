"""Tests for the /reports resource endpoints, using a mocked `ReportService`."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from veris.api.dependencies.services import get_report_service
from veris.reporting.models import ReportManifest
from veris.storage.exceptions import RunNotFoundInStoreError


class _FakeReportService:
    """A `ReportService` double returning a fixed manifest/html pair.

    Deliberately does not subclass `ReportService` — a FastAPI dependency
    override only needs to satisfy the same call signature at runtime, not
    an `isinstance` check, so this avoids constructing a full,
    deeply-nested `ReportViewModel` the router never inspects anyway (it
    only forwards `build_report()`'s tuple to the response).
    """

    def __init__(self, *, run_id: str = "run-1", cached_html: str | None = None) -> None:
        self._run_id = run_id
        self._cached_html = cached_html
        self._manifest = ReportManifest(
            run_id=run_id,
            generated_at=datetime.now(UTC),
            schema_version=1,
            report_version=1,
            included_sections=["overview", "metrics"],
            chart_versions={"trend": "v1"},
        )

    def build_report(self, run_id: str) -> tuple[None, ReportManifest, str]:
        """See `ReportService.build_report`."""
        if run_id != self._run_id:
            raise RunNotFoundInStoreError(f"no such run {run_id!r}")
        return None, self._manifest, "<html><body>report</body></html>"

    def get_cached_html(self, run_id: str) -> str | None:
        """See `ReportService.get_cached_html`."""
        return self._cached_html if run_id == self._run_id else None


@pytest.fixture
def fake_report_service() -> _FakeReportService:
    """A fake service reporting on 'run-1', with nothing cached yet."""
    return _FakeReportService()


def _override(app: FastAPI, service: _FakeReportService) -> None:
    app.dependency_overrides[get_report_service] = lambda: service


def test_get_report_returns_metadata(
    app: FastAPI, client: TestClient, fake_report_service: _FakeReportService
) -> None:
    """GET /reports/{run_id} returns metadata pointing at the download endpoint."""
    _override(app, fake_report_service)
    response = client.get("/api/v1/reports/run-1")
    assert response.status_code == 200
    body = response.json()
    assert body["included_sections"] == ["overview", "metrics"]
    assert body["chart_count"] == 1
    assert body["download_url"] == "/api/v1/reports/run-1/download"


def test_get_report_404_when_missing(
    app: FastAPI, client: TestClient, fake_report_service: _FakeReportService
) -> None:
    """GET /reports/{run_id} 404s for an unknown run id."""
    _override(app, fake_report_service)
    response = client.get("/api/v1/reports/does-not-exist")
    assert response.status_code == 404


def test_download_report_builds_fresh_when_not_cached(
    app: FastAPI, client: TestClient, fake_report_service: _FakeReportService
) -> None:
    """GET /reports/{run_id}/download builds the report when nothing is cached."""
    _override(app, fake_report_service)
    response = client.get("/api/v1/reports/run-1/download")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert "report" in response.text


def test_download_report_prefers_cached_html(app: FastAPI, client: TestClient) -> None:
    """GET /reports/{run_id}/download serves the cached copy when one exists."""
    service = _FakeReportService(cached_html="<html><body>cached</body></html>")
    _override(app, service)
    response = client.get("/api/v1/reports/run-1/download")
    assert response.status_code == 200
    assert "cached" in response.text
