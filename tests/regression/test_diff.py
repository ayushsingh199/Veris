"""Tests for DiffEngine: metric deltas, failure classification, regression score."""

from __future__ import annotations

import pytest

from tests.regression.conftest import make_prediction, make_result, make_summary
from veris.evaluation.results import MetricResult
from veris.regression.diff import DiffEngine


def test_diff_computes_metric_deltas_for_common_metrics() -> None:
    """metric_deltas covers only metrics present in both runs, with correct delta/percent_change."""
    baseline = make_result(
        "run-1",
        summary=make_summary("run-1", metrics=[MetricResult(metric_name="accuracy", value=0.9)]),
    )
    candidate = make_result(
        "run-2",
        summary=make_summary("run-2", metrics=[MetricResult(metric_name="accuracy", value=0.8)]),
    )

    comparison = DiffEngine().diff(baseline, candidate)

    delta = comparison.metric_deltas["accuracy"]
    assert delta.baseline_value == 0.9
    assert delta.candidate_value == 0.8
    assert delta.delta == pytest.approx(-0.1)
    assert delta.percent_change == pytest.approx(-0.1 / 0.9)


def test_diff_excludes_metrics_present_in_only_one_run() -> None:
    """A metric present only in the candidate (or only in the baseline) is excluded."""
    baseline = make_result(
        "run-1",
        summary=make_summary("run-1", metrics=[MetricResult(metric_name="accuracy", value=0.9)]),
    )
    candidate = make_result(
        "run-2",
        summary=make_summary(
            "run-2",
            metrics=[
                MetricResult(metric_name="accuracy", value=0.9),
                MetricResult(metric_name="latency", value=100.0),
            ],
        ),
    )

    comparison = DiffEngine().diff(baseline, candidate)

    assert set(comparison.metric_deltas) == {"accuracy"}


def test_diff_percent_change_is_none_when_baseline_is_zero() -> None:
    """percent_change is None (not a ZeroDivisionError) when baseline_value is 0."""
    baseline = make_result(
        "run-1",
        summary=make_summary("run-1", metrics=[MetricResult(metric_name="cost", value=0.0)]),
    )
    candidate = make_result(
        "run-2",
        summary=make_summary("run-2", metrics=[MetricResult(metric_name="cost", value=0.01)]),
    )

    comparison = DiffEngine().diff(baseline, candidate)

    assert comparison.metric_deltas["cost"].percent_change is None


def test_diff_classifies_new_failure() -> None:
    """A record that succeeded in baseline but failed in candidate is a new_failure."""
    baseline = make_result("run-1", predictions=[make_prediction("rec-1")])
    candidate = make_result("run-1", predictions=[make_prediction("rec-1", error="timeout")])

    comparison = DiffEngine().diff(baseline, candidate)

    assert comparison.new_failures == ["rec-1"]
    assert comparison.resolved_failures == []
    assert comparison.unchanged_failures == []


def test_diff_classifies_resolved_failure() -> None:
    """A record that failed in baseline but succeeded in candidate is a resolved_failure."""
    baseline = make_result("run-1", predictions=[make_prediction("rec-1", error="timeout")])
    candidate = make_result("run-1", predictions=[make_prediction("rec-1")])

    comparison = DiffEngine().diff(baseline, candidate)

    assert comparison.resolved_failures == ["rec-1"]
    assert comparison.new_failures == []


def test_diff_classifies_unchanged_failure() -> None:
    """A record that failed in both runs is an unchanged_failure."""
    baseline = make_result("run-1", predictions=[make_prediction("rec-1", error="timeout")])
    candidate = make_result(
        "run-1", predictions=[make_prediction("rec-1", error="different error")]
    )

    comparison = DiffEngine().diff(baseline, candidate)

    assert comparison.unchanged_failures == ["rec-1"]


def test_diff_classifies_changed_output() -> None:
    """A record that succeeded in both runs with different output is a changed_output delta."""
    baseline = make_result(
        "run-1", predictions=[make_prediction("rec-1", actual_output={"label": "a"})]
    )
    candidate = make_result(
        "run-1", predictions=[make_prediction("rec-1", actual_output={"label": "b"})]
    )

    comparison = DiffEngine().diff(baseline, candidate)

    assert len(comparison.prediction_deltas) == 1
    assert comparison.prediction_deltas[0].status == "changed_output"


def test_diff_unchanged_success_produces_no_prediction_delta() -> None:
    """A record that succeeded identically in both runs produces no PredictionDelta."""
    baseline = make_result(
        "run-1", predictions=[make_prediction("rec-1", actual_output={"label": "a"})]
    )
    candidate = make_result(
        "run-1", predictions=[make_prediction("rec-1", actual_output={"label": "a"})]
    )

    comparison = DiffEngine().diff(baseline, candidate)

    assert comparison.prediction_deltas == []


def test_diff_handles_records_only_in_candidate() -> None:
    """A record only present in the candidate (not the baseline) is handled without error."""
    baseline = make_result("run-1", predictions=[make_prediction("rec-1")])
    candidate = make_result(
        "run-1", predictions=[make_prediction("rec-1"), make_prediction("rec-2", error="new")]
    )

    comparison = DiffEngine().diff(baseline, candidate)

    assert comparison.new_failures == ["rec-2"]


def test_diff_overall_regression_score_reflects_new_failure_rate() -> None:
    """overall_regression_score is the fraction of all records that newly failed."""
    baseline = make_result(
        "run-1",
        predictions=[make_prediction("rec-1"), make_prediction("rec-2"), make_prediction("rec-3")],
    )
    candidate = make_result(
        "run-1",
        predictions=[
            make_prediction("rec-1", error="broke"),
            make_prediction("rec-2"),
            make_prediction("rec-3"),
        ],
    )

    comparison = DiffEngine().diff(baseline, candidate)

    assert comparison.overall_regression_score == pytest.approx(1 / 3)


def test_diff_regression_score_is_zero_with_no_predictions() -> None:
    """overall_regression_score is 0.0 (not a ZeroDivisionError) when both runs have no predictions."""
    baseline = make_result("run-1", predictions=[])
    candidate = make_result("run-1", predictions=[])

    comparison = DiffEngine().diff(baseline, candidate)

    assert comparison.overall_regression_score == 0.0


def test_diff_preserves_run_ids_and_task_name() -> None:
    """The comparison records both run ids and the candidate's task_name."""
    baseline = make_result("run-1")
    candidate = make_result("run-2")

    comparison = DiffEngine().diff(baseline, candidate)

    assert comparison.baseline_run_id == "run-1"
    assert comparison.candidate_run_id == "run-2"
    assert comparison.task_name == "email_classification"
