"""`ReportingStep`: builds and writes the run's standalone HTML report.

Wraps `ReportBuilder` and the `html` exporter — no section, chart, or
formatting logic is duplicated here. Optional: a broken renderer should
never fail an otherwise-successful evaluation, only degrade the pipeline
run to PARTIAL.
"""

from __future__ import annotations

import logging
from pathlib import Path

from veris.pipeline.exceptions import MissingStepOutputError
from veris.pipeline.models import PipelineContext
from veris.pipeline.step import PipelineStep
from veris.reporting.builder import ReportBuilder
from veris.reporting.exporters import export_report
from veris.reporting.manifest import build_report_manifest
from veris.reporting.models import ReportRequest

_LOGGER = logging.getLogger(__name__)


class ReportingStep(PipelineStep):
    """Builds a `ReportViewModel` for the candidate run and writes it as standalone HTML."""

    name = "reporting"
    required = False

    def __init__(
        self,
        *,
        report_builder: ReportBuilder | None = None,
        output_dir: str | Path = "reports",
        public_url_prefix: str | None = None,
    ) -> None:
        """Initialize the step.

        Args:
            report_builder: Builds the report view model. Defaults to a new `ReportBuilder`.
            output_dir: Directory the rendered HTML file is written to.
            public_url_prefix: If given, `context.report_url` is built as
                `f"{public_url_prefix}/{run_id}.html"` instead of the local
                file path — set this to a hosted artifact URL prefix in CI.
        """
        self._report_builder = report_builder or ReportBuilder()
        self._output_dir = Path(output_dir)
        self._public_url_prefix = public_url_prefix

    async def run(self, context: PipelineContext) -> PipelineContext:
        """Build and write the HTML report for the candidate run.

        Args:
            context: The pipeline state so far; must already have
                `evaluation_result` set by `EvaluationStep`.

        Returns:
            `context` with `report_html`, `report_manifest`, and
            `report_url` all set.

        Raises:
            MissingStepOutputError: If `EvaluationStep` has not run yet.
            OSError: If the output directory or file cannot be written.
        """
        evaluation_result = context.evaluation_result
        if evaluation_result is None:
            raise MissingStepOutputError(
                "ReportingStep requires EvaluationStep to have populated "
                "context.evaluation_result first"
            )

        request = ReportRequest(
            result=evaluation_result,
            regression=context.regression_result,
            run_metadata=context.run_metadata,
            artifact_manifest=context.artifact_manifest,
            history=context.history,
        )
        view_model = self._report_builder.build(request)
        manifest = build_report_manifest(request, view_model)
        html = export_report("html", view_model, manifest)

        run_id = evaluation_result.run_id
        self._output_dir.mkdir(parents=True, exist_ok=True)
        report_path = self._output_dir / f"{run_id}.html"
        report_path.write_text(html, encoding="utf-8")

        context.report_html = html
        context.report_manifest = manifest
        context.report_url = (
            f"{self._public_url_prefix}/{run_id}.html"
            if self._public_url_prefix
            else str(report_path)
        )
        _LOGGER.info("Report written: run_id=%s path=%s", run_id, report_path)
        return context
