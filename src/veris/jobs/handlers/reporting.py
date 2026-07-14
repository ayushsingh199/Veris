"""Reporting job handler: builds and writes the HTML report for a persisted run.

Composes `RunStore`, `ReportBuilder`, and the `html` exporter exactly as
`veris.api.services.report_service.ReportService` and
`veris.pipeline.steps.reporting.ReportingStep` already do — this handler
is a third, independent caller of the same unchanged Phase 7/8 building
blocks, not a reimplementation of report generation.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from veris.reporting.builder import ReportBuilder
from veris.reporting.exporters import export_report
from veris.reporting.manifest import build_report_manifest
from veris.reporting.models import ReportRequest
from veris.storage import create_default_run_store

_LOGGER = logging.getLogger(__name__)

_DEFAULT_OUTPUT_DIR = "reports"


async def run_reporting_job(payload: dict[str, Any]) -> dict[str, Any]:
    """Build a run's HTML report and write it to disk.

    Args:
        payload: Must contain `run_id`. May contain `database_url`
            (defaults to `StorageSettings`'s own default) and
            `output_dir` (defaults to `"reports"`).

    Returns:
        A dict with the `run_id` and the path the report was written to.

    Raises:
        KeyError: If `run_id` is missing from the payload.
        RunNotFoundInStoreError: If no run with that id has been persisted.
    """
    run_id = payload["run_id"]
    run_store = create_default_run_store(payload.get("database_url"))
    run_metadata = run_store.get_run_metadata(run_id)
    result = run_store.get_run(run_id)
    artifact_manifest = run_store.get_artifact_manifest(run_id)
    history = run_store.query_runs(task_name=run_metadata.task_name)

    request = ReportRequest(
        result=result,
        regression=None,
        run_metadata=run_metadata,
        artifact_manifest=artifact_manifest,
        history=history,
    )
    builder = ReportBuilder()
    view_model = builder.build(request)
    manifest = build_report_manifest(request, view_model)
    html = export_report("html", view_model, manifest)

    output_dir = Path(payload.get("output_dir", _DEFAULT_OUTPUT_DIR))
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"{run_id}.html"
    output_path.write_text(html, encoding="utf-8")

    _LOGGER.info("Reporting job completed: run_id=%s path=%s", run_id, output_path)
    return {"run_id": run_id, "report_path": str(output_path)}
