"""Tests for `CostAlertPolicy`."""

from __future__ import annotations

from tests.notifications.conftest import make_run_metadata
from veris.notifications.policies.base import AlertContext
from veris.notifications.policies.cost import CostAlertPolicy


def test_passes_below_warning_threshold() -> None:
    """Cost below the warning threshold does not alert."""
    policy = CostAlertPolicy(warning_threshold_usd=1.0, critical_threshold_usd=5.0)
    context = AlertContext(run_metadata=make_run_metadata(metric_values={"cost": 0.5}))
    assert policy.evaluate(context).should_alert is False


def test_critical_above_critical_threshold() -> None:
    """Cost at or above the critical threshold triggers CRITICAL."""
    policy = CostAlertPolicy(warning_threshold_usd=1.0, critical_threshold_usd=5.0)
    context = AlertContext(run_metadata=make_run_metadata(metric_values={"cost": 10.0}))
    decision = policy.evaluate(context)
    assert decision.severity == "CRITICAL"
    assert decision.details["value"] == 10.0


def test_passes_when_cost_metric_absent() -> None:
    """No 'cost' key in metric_values does not alert."""
    policy = CostAlertPolicy()
    context = AlertContext(run_metadata=make_run_metadata(metric_values={"accuracy": 0.9}))
    assert policy.evaluate(context).should_alert is False
