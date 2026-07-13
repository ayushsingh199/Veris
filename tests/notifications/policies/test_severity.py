"""Tests for `SeverityAlertPolicy`."""

from __future__ import annotations

from tests.notifications.conftest import make_run_metadata
from tests.storage.conftest import make_regression_result
from veris.notifications.policies.base import AlertContext
from veris.notifications.policies.severity import SeverityAlertPolicy


def test_passes_without_regression_data() -> None:
    """No regression comparison in context yields should_alert=False."""
    policy = SeverityAlertPolicy()
    decision = policy.evaluate(AlertContext(run_metadata=make_run_metadata()))
    assert decision.should_alert is False
    assert decision.severity == "PASS"


def test_alerts_when_severity_meets_minimum() -> None:
    """A comparison at or above min_severity triggers an alert with that severity."""
    regression = make_regression_result(
        baseline_run_id="a", candidate_run_id="b", overall_severity="CRITICAL"
    )
    policy = SeverityAlertPolicy(min_severity="WARNING")
    decision = policy.evaluate(
        AlertContext(run_metadata=make_run_metadata(), regression=regression)
    )

    assert decision.should_alert is True
    assert decision.severity == "CRITICAL"


def test_does_not_alert_below_minimum() -> None:
    """A comparison below min_severity does not alert."""
    regression = make_regression_result(
        baseline_run_id="a", candidate_run_id="b", overall_severity="WARNING"
    )
    policy = SeverityAlertPolicy(min_severity="CRITICAL")
    decision = policy.evaluate(
        AlertContext(run_metadata=make_run_metadata(), regression=regression)
    )

    assert decision.should_alert is False
    assert decision.severity == "PASS"


def test_alerts_at_exactly_the_minimum() -> None:
    """A comparison exactly at min_severity triggers an alert (inclusive threshold)."""
    regression = make_regression_result(
        baseline_run_id="a", candidate_run_id="b", overall_severity="WARNING"
    )
    policy = SeverityAlertPolicy(min_severity="WARNING")
    decision = policy.evaluate(
        AlertContext(run_metadata=make_run_metadata(), regression=regression)
    )

    assert decision.should_alert is True
