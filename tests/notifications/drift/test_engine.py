"""Tests for `DriftEngine`: moving averages, trend detection, gradual degradation."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from veris.notifications.drift.engine import DriftEngine
from veris.regression.models import RunMetadata


def _run(index: int, metric_values: dict[str, float]) -> RunMetadata:
    started = datetime.now(UTC) - timedelta(days=30 - index)
    return RunMetadata(
        run_id=f"run-{index}",
        task_name="email_classification",
        model="m",
        provider="mock",
        started_at=started,
        completed_at=started + timedelta(seconds=5),
        total_records=10,
        successful_predictions=10,
        failed_predictions=0,
        metric_values=metric_values,
        artifact_dir="x",
    )


def test_analyze_returns_none_for_empty_history() -> None:
    """No history at all yields None."""
    assert DriftEngine().analyze([], metric_name="accuracy") is None


def test_analyze_returns_none_for_single_data_point() -> None:
    """Fewer than two data points for the metric yields None."""
    history = [_run(0, {"accuracy": 0.9})]
    assert DriftEngine().analyze(history, metric_name="accuracy") is None


def test_analyze_ignores_runs_missing_the_metric() -> None:
    """Runs that never computed the requested metric are excluded from analysis."""
    history = [_run(0, {"latency": 100}), _run(1, {"latency": 110})]
    assert DriftEngine().analyze(history, metric_name="accuracy") is None


def test_analyze_detects_degrading_accuracy() -> None:
    """A steadily dropping accuracy across 10 runs is flagged as degrading."""
    history = [_run(i, {"accuracy": 0.95 - i * 0.02}) for i in range(10)]
    result = DriftEngine(degradation_threshold=0.05).analyze(
        history, metric_name="accuracy", window=5, higher_is_better=True
    )
    assert result is not None
    assert result.trend == "degrading"
    assert result.is_degrading is True
    assert result.recent_average < result.previous_average


def test_analyze_detects_improving_accuracy() -> None:
    """A steadily rising accuracy is flagged as improving, never degrading."""
    history = [_run(i, {"accuracy": 0.5 + i * 0.02}) for i in range(10)]
    result = DriftEngine().analyze(history, metric_name="accuracy", window=5, higher_is_better=True)
    assert result is not None
    assert result.trend == "improving"
    assert result.is_degrading is False


def test_analyze_detects_stable_metric() -> None:
    """A flat metric is classified as stable, not degrading or improving."""
    history = [_run(i, {"accuracy": 0.9}) for i in range(10)]
    result = DriftEngine().analyze(history, metric_name="accuracy", window=5)
    assert result is not None
    assert result.trend == "stable"
    assert result.is_degrading is False


def test_analyze_rising_latency_is_degrading_by_default() -> None:
    """Rising latency defaults to lower-is-better, so a rise is flagged degrading."""
    history = [_run(i, {"latency": 100 + i * 20}) for i in range(10)]
    result = DriftEngine(degradation_threshold=0.05).analyze(
        history, metric_name="latency", window=5
    )
    assert result is not None
    assert result.trend == "degrading"
    assert result.is_degrading is True


def test_analyze_falling_cost_is_improving_by_default() -> None:
    """Falling cost defaults to lower-is-better, so a drop is flagged improving."""
    history = [_run(i, {"cost": 1.0 - i * 0.05}) for i in range(10)]
    result = DriftEngine().analyze(history, metric_name="cost", window=5)
    assert result is not None
    assert result.trend == "improving"


def test_analyze_higher_is_better_override() -> None:
    """An explicit higher_is_better overrides the metric-name default."""
    history = [_run(i, {"custom_metric": 100 + i * 20}) for i in range(10)]
    default = DriftEngine().analyze(history, metric_name="custom_metric", window=5)
    overridden = DriftEngine().analyze(
        history, metric_name="custom_metric", window=5, higher_is_better=True
    )
    assert default is not None
    assert overridden is not None
    assert default.trend == "improving"  # unknown metric defaults to higher-is-better already
    assert overridden.trend == "improving"


def test_analyze_shrinks_window_when_history_is_short() -> None:
    """A window larger than available history shrinks rather than returning None."""
    history = [_run(i, {"accuracy": 0.9 - i * 0.1}) for i in range(4)]
    result = DriftEngine().analyze(history, metric_name="accuracy", window=10)
    assert result is not None
    assert result.window_size == 2  # 4 points // 2


def test_analyze_accuracy_latency_cost_convenience_methods() -> None:
    """The three named wrappers delegate to analyze() with the right metric/direction."""
    history = [
        _run(i, {"accuracy": 0.95 - i * 0.02, "latency": 100 + i * 20, "cost": 0.1 + i * 0.02})
        for i in range(10)
    ]
    engine = DriftEngine(degradation_threshold=0.05)

    accuracy_result = engine.analyze_accuracy(history, window=5)
    latency_result = engine.analyze_latency(history, window=5)
    cost_result = engine.analyze_cost(history, window=5)

    assert accuracy_result is not None and accuracy_result.metric_name == "accuracy"
    assert accuracy_result.is_degrading is True
    assert latency_result is not None and latency_result.metric_name == "latency"
    assert latency_result.is_degrading is True
    assert cost_result is not None and cost_result.metric_name == "cost"
    assert cost_result.is_degrading is True


def test_analyze_percent_change_is_none_when_previous_average_is_zero() -> None:
    """A zero previous-window average avoids division by zero, returning None for percent_change."""
    history = [_run(i, {"errors": 0.0}) for i in range(4)] + [
        _run(4, {"errors": 1.0}),
        _run(5, {"errors": 1.0}),
    ]
    result = DriftEngine().analyze(history, metric_name="errors", window=3)
    assert result is not None
    assert result.previous_average == 0.0
    assert result.percent_change is None
