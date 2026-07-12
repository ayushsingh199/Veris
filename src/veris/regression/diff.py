"""The diff engine: compares two `EvaluationResult`s without recomputing anything.

Every value used here — metric scores, prediction outputs, errors — was
already computed by Phase 5 and is read straight from the artifacts
`ArtifactRepository.load_result()` reconstructs. `DiffEngine` only compares.
"""

from __future__ import annotations

import logging

from veris.evaluation.models import PredictionRecord
from veris.evaluation.results import EvaluationResult
from veris.regression.results import (
    MetricDelta,
    PredictionDelta,
    PredictionDeltaStatus,
    RunComparison,
)

_LOGGER = logging.getLogger(__name__)


class DiffEngine:
    """Computes a `RunComparison` between a baseline and a candidate `EvaluationResult`."""

    def diff(self, baseline: EvaluationResult, candidate: EvaluationResult) -> RunComparison:
        """Compare a candidate run against its baseline.

        Args:
            baseline: The baseline run's full result.
            candidate: The candidate run's full result.

        Returns:
            A `RunComparison` describing metric deltas, failure changes, and
            an overall regression score.
        """
        _LOGGER.info("Diffing baseline=%s against candidate=%s", baseline.run_id, candidate.run_id)
        metric_deltas = self._diff_metrics(baseline, candidate)
        new_failures, resolved_failures, unchanged_failures, prediction_deltas = (
            self._diff_predictions(baseline.predictions, candidate.predictions)
        )
        total = len(
            {p.record_id for p in baseline.predictions}
            | {p.record_id for p in candidate.predictions}
        )
        overall_regression_score = (len(new_failures) / total) if total else 0.0

        comparison = RunComparison(
            baseline_run_id=baseline.run_id,
            candidate_run_id=candidate.run_id,
            task_name=candidate.task.task_name,
            metric_deltas=metric_deltas,
            new_failures=new_failures,
            resolved_failures=resolved_failures,
            unchanged_failures=unchanged_failures,
            prediction_deltas=prediction_deltas,
            overall_regression_score=overall_regression_score,
        )
        _LOGGER.info(
            "Diff complete: new_failures=%d resolved_failures=%d regression_score=%.4f",
            len(new_failures),
            len(resolved_failures),
            overall_regression_score,
        )
        return comparison

    def _diff_metrics(
        self, baseline: EvaluationResult, candidate: EvaluationResult
    ) -> dict[str, MetricDelta]:
        """Compute per-metric deltas for metrics present in both runs.

        Args:
            baseline: The baseline run's full result.
            candidate: The candidate run's full result.

        Returns:
            metric_name -> MetricDelta, for the intersection of both runs' metrics.
        """
        baseline_metrics = {m.metric_name: m.value for m in baseline.summary.metrics}
        candidate_metrics = {m.metric_name: m.value for m in candidate.summary.metrics}
        deltas: dict[str, MetricDelta] = {}
        for name in sorted(set(baseline_metrics) & set(candidate_metrics)):
            baseline_value = baseline_metrics[name]
            candidate_value = candidate_metrics[name]
            delta = candidate_value - baseline_value
            percent_change = (delta / baseline_value) if baseline_value != 0 else None
            deltas[name] = MetricDelta(
                metric_name=name,
                baseline_value=baseline_value,
                candidate_value=candidate_value,
                delta=delta,
                percent_change=percent_change,
            )
        return deltas

    def _diff_predictions(
        self,
        baseline_predictions: list[PredictionRecord],
        candidate_predictions: list[PredictionRecord],
    ) -> tuple[list[str], list[str], list[str], list[PredictionDelta]]:
        """Classify every record as a new/resolved/unchanged failure or a changed output.

        Args:
            baseline_predictions: The baseline run's predictions.
            candidate_predictions: The candidate run's predictions.

        Returns:
            A tuple of (new_failures, resolved_failures, unchanged_failures,
            prediction_deltas), where prediction_deltas covers every record
            whose status was not "unchanged success".
        """
        baseline_by_id = {p.record_id: p for p in baseline_predictions}
        candidate_by_id = {p.record_id: p for p in candidate_predictions}
        all_ids = sorted(set(baseline_by_id) | set(candidate_by_id))

        new_failures: list[str] = []
        resolved_failures: list[str] = []
        unchanged_failures: list[str] = []
        prediction_deltas: list[PredictionDelta] = []

        for record_id in all_ids:
            baseline_record = baseline_by_id.get(record_id)
            candidate_record = candidate_by_id.get(record_id)
            baseline_failed = baseline_record is not None and baseline_record.error is not None
            candidate_failed = candidate_record is not None and candidate_record.error is not None

            status: PredictionDeltaStatus | None = None
            if not baseline_failed and candidate_failed:
                new_failures.append(record_id)
                status = "new_failure"
            elif baseline_failed and not candidate_failed:
                resolved_failures.append(record_id)
                status = "resolved_failure"
            elif baseline_failed and candidate_failed:
                unchanged_failures.append(record_id)
                status = "unchanged_failure"
            elif (
                baseline_record is not None
                and candidate_record is not None
                and baseline_record.actual_output != candidate_record.actual_output
            ):
                status = "changed_output"

            if status is not None:
                prediction_deltas.append(
                    PredictionDelta(
                        record_id=record_id,
                        status=status,
                        baseline_error=baseline_record.error if baseline_record else None,
                        candidate_error=candidate_record.error if candidate_record else None,
                        baseline_output=baseline_record.actual_output if baseline_record else None,
                        candidate_output=(
                            candidate_record.actual_output if candidate_record else None
                        ),
                    )
                )

        return new_failures, resolved_failures, unchanged_failures, prediction_deltas
