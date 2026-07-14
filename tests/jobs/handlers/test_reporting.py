"""Tests for the reporting job handler."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.storage.conftest import make_result
from veris.jobs.handlers.reporting import run_reporting_job
from veris.storage import create_default_run_store


async def test_run_reporting_job_writes_html_and_returns_its_path(tmp_path: Path) -> None:
    """A persisted run's report is written under output_dir as `<run_id>.html`."""
    database_url = f"sqlite:///{tmp_path / 'veris.db'}"
    run_store = create_default_run_store(database_url)
    run_store.save_run(make_result("run-1"))

    output_dir = tmp_path / "reports"
    outcome = await run_reporting_job(
        {"run_id": "run-1", "database_url": database_url, "output_dir": str(output_dir)}
    )

    assert outcome["run_id"] == "run-1"
    report_path = Path(outcome["report_path"])
    assert report_path == output_dir / "run-1.html"
    assert report_path.is_file()
    assert "<html" in report_path.read_text(encoding="utf-8").lower()


async def test_run_reporting_job_defaults_output_dir_to_reports(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Without output_dir, the report is written to './reports' (relative to cwd)."""
    monkeypatch.chdir(tmp_path)
    database_url = "sqlite:///veris.db"
    run_store = create_default_run_store(database_url)
    run_store.save_run(make_result("run-1"))

    outcome = await run_reporting_job({"run_id": "run-1", "database_url": database_url})

    assert outcome["report_path"].endswith("reports/run-1.html")
    assert (tmp_path / "reports" / "run-1.html").is_file()


async def test_run_reporting_job_raises_key_error_without_a_run_id() -> None:
    """A payload missing run_id raises KeyError."""
    with pytest.raises(KeyError):
        await run_reporting_job({})
