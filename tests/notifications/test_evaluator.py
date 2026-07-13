"""Tests for `AlertEvaluator`: failure isolation and severity combination."""

from __future__ import annotations

from tests.notifications.conftest import make_run_metadata
from veris.notifications.evaluator import AlertEvaluator
from veris.notifications.policies.base import AlertContext, AlertDecision, AlertPolicy


class _AlwaysAlertsPolicy(AlertPolicy):
    name = "always_alerts"

    def evaluate(self, context: AlertContext) -> AlertDecision:
        return AlertDecision(
            policy_name=self.name, should_alert=True, severity="CRITICAL", reason="always"
        )


class _NeverAlertsPolicy(AlertPolicy):
    name = "never_alerts"

    def evaluate(self, context: AlertContext) -> AlertDecision:
        return AlertDecision(
            policy_name=self.name, should_alert=False, severity="PASS", reason="never"
        )


class _ExplodingPolicy(AlertPolicy):
    name = "exploding"

    def evaluate(self, context: AlertContext) -> AlertDecision:
        raise RuntimeError("policy bug")


def test_evaluate_runs_every_policy() -> None:
    """evaluate() returns one decision per policy, in order."""
    evaluator = AlertEvaluator([_AlwaysAlertsPolicy(), _NeverAlertsPolicy()])
    context = AlertContext(run_metadata=make_run_metadata())

    decisions = evaluator.evaluate(context)
    assert [d.policy_name for d in decisions] == ["always_alerts", "never_alerts"]


def test_evaluate_isolates_a_failing_policy() -> None:
    """A policy that raises is skipped, not fatal to the others."""
    evaluator = AlertEvaluator([_AlwaysAlertsPolicy(), _ExplodingPolicy(), _NeverAlertsPolicy()])
    context = AlertContext(run_metadata=make_run_metadata())

    decisions = evaluator.evaluate(context)
    assert [d.policy_name for d in decisions] == ["always_alerts", "never_alerts"]


def test_overall_severity_combines_only_alerting_decisions() -> None:
    """overall_severity ignores decisions with should_alert=False."""
    evaluator = AlertEvaluator([])
    decisions = [
        AlertDecision(policy_name="a", should_alert=True, severity="WARNING", reason="x"),
        AlertDecision(policy_name="b", should_alert=False, severity="CRITICAL", reason="y"),
    ]
    assert evaluator.overall_severity(decisions) == "WARNING"


def test_overall_severity_is_pass_when_nothing_fires() -> None:
    """No alerting decisions combine to PASS."""
    evaluator = AlertEvaluator([])
    assert evaluator.overall_severity([]) == "PASS"
