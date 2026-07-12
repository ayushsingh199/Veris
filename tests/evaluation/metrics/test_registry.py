"""Tests for the metric registry."""

from __future__ import annotations

import pytest

from veris.evaluation.exceptions import MetricNotRegisteredError
from veris.evaluation.metrics.base import Metric
from veris.evaluation.metrics.registry import get_metric_class, list_metrics, register_metric
from veris.evaluation.models import EvaluationTask, PredictionRecord
from veris.evaluation.results import MetricResult


class _FakeMetric(Metric):
    name = "fake-metric"

    async def evaluate(
        self, predictions: list[PredictionRecord], *, task: EvaluationTask
    ) -> MetricResult:
        return MetricResult(metric_name=self.name, value=1.0)


def test_register_and_get_metric_class_round_trips() -> None:
    """A registered metric can be retrieved by name."""
    register_metric("fake-registry-test-metric", _FakeMetric)

    assert get_metric_class("fake-registry-test-metric") is _FakeMetric


def test_builtin_metrics_are_registered_on_import() -> None:
    """Importing veris.evaluation.metrics registers all six built-in metrics."""
    import veris.evaluation.metrics  # noqa: F401

    names = list_metrics()
    for expected in [
        "accuracy",
        "category_accuracy",
        "latency",
        "token_usage",
        "cost",
        "summary_judge",
    ]:
        assert expected in names


def test_get_metric_class_raises_for_unknown_name() -> None:
    """An unregistered metric name raises a descriptive error."""
    with pytest.raises(MetricNotRegisteredError, match="definitely-not-a-real-metric"):
        get_metric_class("definitely-not-a-real-metric")


def test_register_metric_rejects_blank_name() -> None:
    """A blank metric name is rejected."""
    with pytest.raises(ValueError, match="blank"):
        register_metric("", _FakeMetric)


def test_register_metric_rejects_non_metric_subclass() -> None:
    """A class that does not subclass Metric is rejected."""

    class _NotAMetric:
        pass

    with pytest.raises(ValueError, match="Metric"):
        register_metric("not-a-metric", _NotAMetric)  # type: ignore[arg-type]


def test_register_metric_overwrite_logs_warning(caplog: pytest.LogCaptureFixture) -> None:
    """Re-registering a name under a different class logs a warning but succeeds."""

    class _OtherFakeMetric(Metric):
        name = "other-fake-metric"

        async def evaluate(
            self, predictions: list[PredictionRecord], *, task: EvaluationTask
        ) -> MetricResult:
            return MetricResult(metric_name=self.name, value=0.0)

    register_metric("overwrite-fake-metric", _FakeMetric)
    with caplog.at_level("WARNING", logger="veris.evaluation.metrics.registry"):
        register_metric("overwrite-fake-metric", _OtherFakeMetric)

    assert get_metric_class("overwrite-fake-metric") is _OtherFakeMetric
    assert any("Overwriting" in record.message for record in caplog.records)
