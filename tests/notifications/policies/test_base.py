"""Tests for `AlertContext`, `AlertDecision`, and `AbsoluteMetricThresholdPolicy`."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from tests.notifications.conftest import make_run_metadata
from veris.notifications.policies.base import (
    AbsoluteMetricThresholdPolicy,
    AlertContext,
    AlertDecision,
)


def test_alert_decision_rejects_unregistered_severity() -> None:
    """severity must be a registered severity name."""
    with pytest.raises(ValidationError):
        AlertDecision(policy_name="p", should_alert=True, severity="NOT_A_SEVERITY", reason="x")


def test_alert_decision_rejects_blank_policy_name_and_reason() -> None:
    """policy_name and reason must not be blank."""
    with pytest.raises(ValidationError):
        AlertDecision(policy_name="  ", should_alert=False, severity="PASS", reason="x")
    with pytest.raises(ValidationError):
        AlertDecision(policy_name="p", should_alert=False, severity="PASS", reason="")


def test_alert_context_defaults_regression_and_drift_to_none() -> None:
    """AlertContext only requires run_metadata."""
    context = AlertContext(run_metadata=make_run_metadata())
    assert context.regression is None
    assert context.drift is None


def test_threshold_policy_rejects_negative_thresholds() -> None:
    """Negative thresholds are rejected."""
    with pytest.raises(ValueError, match="must not be negative"):
        AbsoluteMetricThresholdPolicy(
            metric_name="latency",
            direction="increase_is_bad",
            warning_threshold=-1,
            critical_threshold=10,
        )


def test_threshold_policy_rejects_critical_less_strict_than_warning_for_increase() -> None:
    """For increase_is_bad, critical must be >= warning."""
    with pytest.raises(ValueError, match="at least as strict"):
        AbsoluteMetricThresholdPolicy(
            metric_name="latency",
            direction="increase_is_bad",
            warning_threshold=100,
            critical_threshold=50,
        )


def test_threshold_policy_rejects_critical_less_strict_than_warning_for_decrease() -> None:
    """For decrease_is_bad, critical must be <= warning."""
    with pytest.raises(ValueError, match="at least as strict"):
        AbsoluteMetricThresholdPolicy(
            metric_name="accuracy",
            direction="decrease_is_bad",
            warning_threshold=0.5,
            critical_threshold=0.6,
        )


def test_threshold_policy_passes_when_metric_absent() -> None:
    """A metric not present on run_metadata yields should_alert=False, severity PASS."""

    class _TestPolicy(AbsoluteMetricThresholdPolicy):
        name = "test_policy"

    policy = _TestPolicy(
        metric_name="latency",
        direction="increase_is_bad",
        warning_threshold=100,
        critical_threshold=200,
    )
    context = AlertContext(run_metadata=make_run_metadata(metric_values={"accuracy": 0.9}))
    decision = policy.evaluate(context)
    assert decision.should_alert is False
    assert decision.severity == "PASS"


def test_threshold_policy_increase_is_bad_thresholds() -> None:
    """increase_is_bad: WARNING at warning_threshold, CRITICAL at critical_threshold."""

    class _TestPolicy(AbsoluteMetricThresholdPolicy):
        name = "test_policy"

    policy = _TestPolicy(
        metric_name="latency",
        direction="increase_is_bad",
        warning_threshold=100,
        critical_threshold=200,
    )

    passing = AlertContext(run_metadata=make_run_metadata(metric_values={"latency": 50}))
    warning = AlertContext(run_metadata=make_run_metadata(metric_values={"latency": 150}))
    critical = AlertContext(run_metadata=make_run_metadata(metric_values={"latency": 250}))

    assert policy.evaluate(passing).severity == "PASS"
    assert policy.evaluate(warning).severity == "WARNING"
    assert policy.evaluate(critical).severity == "CRITICAL"
    assert policy.evaluate(critical).should_alert is True


def test_threshold_policy_decrease_is_bad_thresholds() -> None:
    """decrease_is_bad: WARNING at or below warning_threshold, CRITICAL at or below critical_threshold."""

    class _TestPolicy(AbsoluteMetricThresholdPolicy):
        name = "test_policy"

    policy = _TestPolicy(
        metric_name="accuracy",
        direction="decrease_is_bad",
        warning_threshold=0.8,
        critical_threshold=0.6,
    )

    passing = AlertContext(run_metadata=make_run_metadata(metric_values={"accuracy": 0.95}))
    warning = AlertContext(run_metadata=make_run_metadata(metric_values={"accuracy": 0.75}))
    critical = AlertContext(run_metadata=make_run_metadata(metric_values={"accuracy": 0.5}))

    assert policy.evaluate(passing).severity == "PASS"
    assert policy.evaluate(warning).severity == "WARNING"
    assert policy.evaluate(critical).severity == "CRITICAL"
