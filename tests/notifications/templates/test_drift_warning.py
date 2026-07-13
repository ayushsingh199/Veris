"""Tests for `SlowDriftWarningTemplate`."""

from __future__ import annotations

from tests.notifications.conftest import make_drift_result
from veris.notifications.templates.drift_warning import SlowDriftWarningTemplate


def test_render_is_always_warning_severity() -> None:
    """Slow drift is a gradual signal — always WARNING, distinct from a CRITICAL regression."""
    drift = make_drift_result()
    message = SlowDriftWarningTemplate(drift).render()
    assert message.severity == "WARNING"


def test_render_includes_metric_and_trend_details() -> None:
    """summary_fields surfaces the metric, trend, and both window averages."""
    drift = make_drift_result(
        metric_name="latency", trend="degrading", recent_average=150.0, previous_average=100.0
    )
    message = SlowDriftWarningTemplate(drift).render()
    assert message.summary_fields["Metric"] == "latency"
    assert message.summary_fields["Trend"] == "degrading"
    assert message.summary_fields["Recent Average"] == "150"
    assert message.summary_fields["Previous Average"] == "100"


def test_render_dedup_key_scoped_to_task_and_metric() -> None:
    """The dedup key includes task_name and metric_name."""
    drift = make_drift_result(task_name="email_classification", metric_name="accuracy")
    message = SlowDriftWarningTemplate(drift).render()
    assert message.metadata["dedup_key"] == "drift:email_classification:accuracy"


def test_render_handles_none_percent_change() -> None:
    """A None percent_change (zero previous average) doesn't crash rendering."""
    drift = make_drift_result(percent_change=None)
    message = SlowDriftWarningTemplate(drift).render()
    assert "0.0%" in message.body
