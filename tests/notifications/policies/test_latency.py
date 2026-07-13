"""Tests for `LatencyAlertPolicy`."""

from __future__ import annotations

from tests.notifications.conftest import make_run_metadata
from veris.notifications.policies.base import AlertContext
from veris.notifications.policies.latency import LatencyAlertPolicy


def test_passes_below_warning_threshold() -> None:
    """Latency below the warning threshold does not alert."""
    policy = LatencyAlertPolicy(warning_threshold_ms=1000, critical_threshold_ms=3000)
    context = AlertContext(run_metadata=make_run_metadata(metric_values={"latency": 500}))
    assert policy.evaluate(context).should_alert is False


def test_warns_between_thresholds() -> None:
    """Latency between the two thresholds triggers WARNING."""
    policy = LatencyAlertPolicy(warning_threshold_ms=1000, critical_threshold_ms=3000)
    context = AlertContext(run_metadata=make_run_metadata(metric_values={"latency": 1500}))
    decision = policy.evaluate(context)
    assert decision.should_alert is True
    assert decision.severity == "WARNING"


def test_critical_above_critical_threshold() -> None:
    """Latency at or above the critical threshold triggers CRITICAL."""
    policy = LatencyAlertPolicy(warning_threshold_ms=1000, critical_threshold_ms=3000)
    context = AlertContext(run_metadata=make_run_metadata(metric_values={"latency": 4000}))
    decision = policy.evaluate(context)
    assert decision.severity == "CRITICAL"


def test_passes_when_latency_metric_absent() -> None:
    """No 'latency' key in metric_values does not alert."""
    policy = LatencyAlertPolicy()
    context = AlertContext(run_metadata=make_run_metadata(metric_values={"accuracy": 0.9}))
    assert policy.evaluate(context).should_alert is False
