"""`ReportService`: application-service wrapper over `ReportBuilder` + the `html` exporter.

Composes `RunStore`, `ComparisonRepository`, and `ReportBuilder` exactly as
Phase 7/8 already built them — no section, chart, or formatting logic is
duplicated. Report generation can also run as a FastAPI background task
(Part J) via `generate_and_cache()`, so a request that triggered an
evaluation doesn't have to wait for the HTML report to render.
"""

from __future__ import annotations

import logging
from pathlib import Path

from veris.api.exceptions.api_exceptions import ServiceUnavailableAPIError
from veris.regression.models import RunMetadata
from veris.regression.reports import RegressionResult
from veris.regression.repository import ComparisonRepository
from veris.reporting.builder import ReportBuilder
from veris.reporting.exporters import export_report
from veris.reporting.manifest import build_report_manifest
from veris.reporting.models import ReportManifest, ReportRequest
from veris.reporting.view_models.report import ReportViewModel
from veris.storage.run_store import RunStore

_LOGGER = logging.getLogger(__name__)


class ReportService:
    """Builds (and optionally caches to disk) the HTML report for a persisted run."""

    def __init__(
        self,
        *,
        run_store: RunStore | None,
        comparison_repository: ComparisonRepository | None,
        report_builder: ReportBuilder,
        output_dir: str | Path,
    ) -> None:
        """Initialize the service.

        Args:
            run_store: Where the run and its history are read from.
            comparison_repository: Where a matching comparison, if any, is read from.
            report_builder: Builds the report view model.
            output_dir: Directory background-generated reports are cached under.
        """
        self._run_store = run_store
        self._comparison_repository = comparison_repository
        self._report_builder = report_builder
        self._output_dir = Path(output_dir)

    def build_report(self, run_id: str) -> tuple[ReportViewModel, ReportManifest, str]:
        """Build a run's report view model, manifest, and rendered HTML.

        Args:
            run_id: The run to report on.

        Returns:
            A `(view_model, manifest, html)` tuple.

        Raises:
            ServiceUnavailableAPIError: If no `RunStore` is configured.
            RunNotFoundInStoreError: If no run with that id has been persisted.
        """
        if self._run_store is None:
            raise ServiceUnavailableAPIError(
                "Persistent storage is not configured for this deployment."
            )
        run_metadata = self._run_store.get_run_metadata(run_id)
        result = self._run_store.get_run(run_id)
        artifact_manifest = self._run_store.get_artifact_manifest(run_id)
        history = self._run_store.query_runs(task_name=run_metadata.task_name)
        regression = self._find_regression_for_run(run_metadata)

        request = ReportRequest(
            result=result,
            regression=regression,
            run_metadata=run_metadata,
            artifact_manifest=artifact_manifest,
            history=history,
        )
        view_model = self._report_builder.build(request)
        manifest = build_report_manifest(request, view_model)
        html = export_report("html", view_model, manifest)
        return view_model, manifest, html

    def generate_and_cache(self, run_id: str) -> None:
        """Build a run's report and write it to disk. Intended for a background task.

        Args:
            run_id: The run to report on.

        Notes:
            Never raises: a failure here only means the next
            `get_cached_html()`/`build_report()` call rebuilds from
            scratch, so it is logged and swallowed rather than propagated
            to a background task FastAPI has no caller left to report to.
        """
        try:
            _, _, html = self.build_report(run_id)
        except Exception:
            _LOGGER.exception("Background report generation failed: run_id=%s", run_id)
            return
        self._output_dir.mkdir(parents=True, exist_ok=True)
        (self._output_dir / f"{run_id}.html").write_text(html, encoding="utf-8")
        _LOGGER.info("Cached report to disk: run_id=%s", run_id)

    def get_cached_html(self, run_id: str) -> str | None:
        """Return a previously cached report's HTML, if one exists on disk.

        Args:
            run_id: The run to look up.

        Returns:
            The cached HTML, or None if nothing has been cached yet.
        """
        path = self._output_dir / f"{run_id}.html"
        return path.read_text(encoding="utf-8") if path.is_file() else None

    def _find_regression_for_run(self, run_metadata: RunMetadata) -> RegressionResult | None:
        """Find the comparison (if any) whose candidate run is this one.

        Args:
            run_metadata: The candidate run to find a comparison for.

        Returns:
            The matching `RegressionResult`, or None if this run has never
            been compared against a baseline.
        """
        if self._comparison_repository is None:
            return None
        for comparison_id in self._comparison_repository.list_comparisons(
            task_name=run_metadata.task_name
        ):
            result = self._comparison_repository.get_comparison(comparison_id)
            if result.summary.candidate_run_id == run_metadata.run_id:
                return result
        return None
