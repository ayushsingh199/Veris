"""Tests for `DriftAlertPolicy`."""

from __future__ import annotations

import pytest

from tests.notifications.conftest import make_drift_result, make_run_metadata
from veris.notifications.policies.base import AlertContext
from veris.notifications.policies.drift import DriftAlertPolicy


def test_rejects_unregistered_alert_severity() -> None:
    """alert_severity must be a registered severity name."""
    with pytest.raises(ValueError, match="severity"):
        DriftAlertPolicy(alert_severity="NOT_A_SEVERITY")


def test_passes_without_drift_data() -> None:
    """No drift analysis in context yields should_alert=False."""
    policy = DriftAlertPolicy()
    decision = policy.evaluate(AlertContext(run_metadata=make_run_metadata()))
    assert decision.should_alert is False
    assert decision.severity == "PASS"


def test_alerts_when_drift_is_degrading() -> None:
    """A degrading DriftResult triggers an alert at the configured severity."""
    policy = DriftAlertPolicy(alert_severity="CRITICAL")
    drift = make_drift_result(is_degrading=True, metric_name="accuracy")
    decision = policy.evaluate(AlertContext(run_metadata=make_run_metadata(), drift=drift))

    assert decision.should_alert is True
    assert decision.severity == "CRITICAL"
    assert decision.details["metric_name"] == "accuracy"


def test_does_not_alert_when_drift_is_stable() -> None:
    """A stable (non-degrading) DriftResult does not alert."""
    policy = DriftAlertPolicy()
    drift = make_drift_result(is_degrading=False, trend="stable")
    decision = policy.evaluate(AlertContext(run_metadata=make_run_metadata(), drift=drift))

    assert decision.should_alert is False
