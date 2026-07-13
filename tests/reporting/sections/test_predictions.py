"""Tests for `build_prediction_section`."""

from __future__ import annotations

from tests.reporting.conftest import make_prediction, make_regression_result, make_result
from veris.regression.results import PredictionDelta
from veris.reporting.sections.predictions import _MAX_ROWS, build_prediction_section


def test_prediction_section_without_regression_uses_success_failure_badges() -> None:
    """Without a comparison, rows use plain success/failure badges and no diff class."""
    result = make_result(
        "run-1",
        predictions=[
            make_prediction("rec-1"),
            make_prediction("rec-2", error="timeout", actual_output=None),
        ],
    )
    section = build_prediction_section(result, None)

    assert section.total_shown == 2
    assert section.total_available == 2
    by_id = {row.record_id: row for row in section.rows}
    assert by_id["rec-1"].status_badge.label == "Success"
    assert by_id["rec-1"].diff_class is None
    assert by_id["rec-2"].status_badge.label == "Failed"
    assert by_id["rec-2"].error == "timeout"


def test_prediction_section_with_regression_applies_diff_classes_and_sorts_new_failures_first() -> (
    None
):
    """With a comparison, diff-flagged rows get a CSS class and sort before untouched ones."""
    result = make_result(
        "run-2",
        predictions=[
            make_prediction("rec-unchanged"),
            make_prediction("rec-1"),
            make_prediction("rec-2"),
        ],
    )
    regression = make_regression_result(baseline_run_id="run-1", candidate_run_id="run-2")
    comparison = regression.comparison.model_copy(
        update={
            "prediction_deltas": [
                PredictionDelta(record_id="rec-1", status="new_failure"),
                PredictionDelta(record_id="rec-2", status="resolved_failure"),
            ]
        }
    )
    regression = regression.model_copy(update={"comparison": comparison})

    section = build_prediction_section(result, regression)
    assert section.rows[0].record_id == "rec-1"
    assert section.rows[0].diff_class == "diff-new-failure"
    assert section.rows[1].record_id == "rec-2"
    assert section.rows[1].diff_class == "diff-resolved-failure"
    assert section.rows[2].record_id == "rec-unchanged"
    assert section.rows[2].diff_class is None


def test_prediction_section_caps_rows_at_max() -> None:
    """More predictions than _MAX_ROWS are capped, but total_available reports the true count."""
    predictions = [make_prediction(f"rec-{i}") for i in range(_MAX_ROWS + 25)]
    result = make_result("run-1", predictions=predictions)
    section = build_prediction_section(result, None)

    assert section.total_shown == _MAX_ROWS
    assert section.total_available == _MAX_ROWS + 25
    assert len(section.rows) == _MAX_ROWS


def test_prediction_section_renders_missing_output_as_em_dash() -> None:
    """A None actual_output (a failed prediction) renders as an em dash, not 'None'."""
    result = make_result(
        "run-1", predictions=[make_prediction("rec-1", error="boom", actual_output=None)]
    )
    section = build_prediction_section(result, None)
    assert section.rows[0].actual_display == "—"
