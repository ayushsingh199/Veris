"""Tests for `build_metric_section`."""

from __future__ import annotations

from tests.reporting.conftest import make_regression_result, make_result, make_summary
from veris.evaluation.results import EvaluationResult, MetricResult
from veris.regression.reports import RegressionResult
from veris.regression.results import MetricDelta
from veris.reporting.sections.metrics import build_metric_section


def test_metric_section_without_regression_has_no_baseline_or_delta() -> None:
    """Without a comparison, every row's baseline/delta fields are None."""
    result = make_result("run-1")
    section = build_metric_section(result, None)

    assert len(section.rows) == 1
    row = section.rows[0]
    assert row.name == "accuracy"
    assert row.display_value == "90.0%"
    assert row.baseline_display_value is None
    assert row.delta_display is None
    assert row.trend is None


def _result_with_accuracy(run_id: str, value: float) -> EvaluationResult:
    return make_result(
        run_id,
        summary=make_summary(run_id, metrics=[MetricResult(metric_name="accuracy", value=value)]),
    )


def _regression_with_delta(*, baseline: float, candidate: float, delta: float) -> RegressionResult:
    regression = make_regression_result(baseline_run_id="run-1", candidate_run_id="run-2")
    comparison = regression.comparison.model_copy(
        update={
            "metric_deltas": {
                "accuracy": MetricDelta(
                    metric_name="accuracy",
                    baseline_value=baseline,
                    candidate_value=candidate,
                    delta=delta,
                )
            }
        }
    )
    return regression.model_copy(update={"comparison": comparison})


def test_metric_section_with_regression_includes_baseline_and_trend() -> None:
    """With a comparison, a matching MetricDelta populates baseline/delta/trend."""
    result = _result_with_accuracy("run-2", 0.9)
    regression = _regression_with_delta(baseline=0.8, candidate=0.9, delta=0.1)

    section = build_metric_section(result, regression)
    row = section.rows[0]
    assert row.baseline_display_value == "80.0%"
    assert row.delta_display == "+0.1"
    assert row.trend == "up"


def test_metric_section_trend_down_and_flat() -> None:
    """delta < 0 maps to 'down'; delta == 0 maps to 'flat'."""
    result = _result_with_accuracy("run-2", 0.8)
    down_regression = _regression_with_delta(baseline=0.9, candidate=0.8, delta=-0.1)
    section = build_metric_section(result, down_regression)
    assert section.rows[0].trend == "down"

    flat_regression = _regression_with_delta(baseline=0.8, candidate=0.8, delta=0.0)
    section = build_metric_section(result, flat_regression)
    assert section.rows[0].trend == "flat"
