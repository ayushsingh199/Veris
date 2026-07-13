"""Prediction diffs section: per-record outcomes, diff-highlighted when a comparison exists.

Runs can have hundreds of predictions; the table is capped at
`_MAX_ROWS` and, when a regression comparison is available, sorted so the
most interesting rows (new failures first) appear before the cap trims
anything.
"""

from __future__ import annotations

import json
import logging
from typing import Any

from veris.evaluation.models import PredictionRecord
from veris.evaluation.results import EvaluationResult
from veris.regression.reports import RegressionResult
from veris.regression.results import PredictionDelta
from veris.reporting.formatting import diff_status_badge, format_ms, prediction_status_badge
from veris.reporting.view_models.sections import PredictionRowVM, PredictionSection

_LOGGER = logging.getLogger(__name__)
_MAX_ROWS = 200
_DIFF_PRIORITY = {
    "new_failure": 0,
    "changed_output": 1,
    "resolved_failure": 2,
    "unchanged_failure": 3,
}


def build_prediction_section(
    result: EvaluationResult, regression: RegressionResult | None
) -> PredictionSection:
    """Build the report's prediction diffs section.

    Args:
        result: The evaluation run being reported on.
        regression: A baseline-vs-candidate comparison for this run, if any.

    Returns:
        The populated `PredictionSection`, capped at `_MAX_ROWS` rows.
    """
    deltas_by_id = (
        {delta.record_id: delta for delta in regression.comparison.prediction_deltas}
        if regression is not None
        else {}
    )
    ordered = sorted(result.predictions, key=lambda p: _priority(p, deltas_by_id))
    shown = ordered[:_MAX_ROWS]
    rows = [_build_row(prediction, deltas_by_id.get(prediction.record_id)) for prediction in shown]
    _LOGGER.debug(
        "Built prediction section: run_id=%s total=%d shown=%d",
        result.run_id,
        len(result.predictions),
        len(rows),
    )
    return PredictionSection(
        rows=rows, total_shown=len(rows), total_available=len(result.predictions)
    )


def _priority(prediction: PredictionRecord, deltas_by_id: dict[str, PredictionDelta]) -> int:
    """Rank a prediction for sort order: diff-flagged rows first, in severity order.

    Args:
        prediction: The prediction to rank.
        deltas_by_id: record_id -> PredictionDelta, for runs with a comparison.

    Returns:
        A lower number sorts earlier.
    """
    delta = deltas_by_id.get(prediction.record_id)
    if delta is None:
        return len(_DIFF_PRIORITY) + 1
    return _DIFF_PRIORITY.get(delta.status, len(_DIFF_PRIORITY))


def _build_row(prediction: PredictionRecord, delta: PredictionDelta | None) -> PredictionRowVM:
    """Build one prediction row, diff-highlighted if a `PredictionDelta` is available.

    Args:
        prediction: The prediction to render.
        delta: This record's baseline-vs-candidate delta, if a comparison was run.

    Returns:
        The populated `PredictionRowVM`.
    """
    if delta is not None:
        status_badge = diff_status_badge(delta.status)
        diff_class = f"diff-{delta.status.replace('_', '-')}"
    else:
        status_badge = prediction_status_badge(prediction.error)
        diff_class = None

    return PredictionRowVM(
        record_id=prediction.record_id,
        status_badge=status_badge,
        diff_class=diff_class,
        expected_display=_format_output(prediction.expected_output),
        actual_display=_format_output(prediction.actual_output),
        error=prediction.error,
        latency_display=(
            format_ms(prediction.latency_ms) if prediction.latency_ms is not None else None
        ),
    )


def _format_output(output: dict[str, Any] | None) -> str:
    """Render a prediction's input/output dict as compact, sorted JSON for display.

    Args:
        output: The dict to render, or None.

    Returns:
        A JSON string, or an em dash if `output` is None.
    """
    if output is None:
        return "—"
    return json.dumps(output, sort_keys=True)
