"""`RegressionAlertPolicy`: alerts on the magnitude of a baseline-vs-candidate comparison.

Distinct from `SeverityAlertPolicy`: this policy judges the regression
score and new-failure count directly, independent of whatever severity
the regression rules themselves assigned.
"""

from __future__ import annotations

import logging

from veris.notifications.policies.base import (
    AlertContext,
    AlertDecision,
    AlertPolicy,
    validate_severity_name,
)

_LOGGER = logging.getLogger(__name__)


class RegressionAlertPolicy(AlertPolicy):
    """Alerts when a comparison's regression score or new-failure count crosses a threshold."""

    name = "regression_alert"

    def __init__(self, *, score_threshold: float = 0.05, alert_severity: str = "WARNING") -> None:
        """Initialize the policy.

        Args:
            score_threshold: The minimum `overall_regression_score` (a
                fraction in `[0.0, 1.0]`) that triggers an alert.
            alert_severity: The severity to report when this policy fires.

        Raises:
            ValueError: If `score_threshold` is outside `[0.0, 1.0]`, or
                `alert_severity` is not a registered severity.
        """
        if not (0.0 <= score_threshold <= 1.0):
            raise ValueError(f"score_threshold must be in [0.0, 1.0], got {score_threshold}")
        self._score_threshold = score_threshold
        self._alert_severity = validate_severity_name(alert_severity)

    def evaluate(self, context: AlertContext) -> AlertDecision:
        """Evaluate the regression score and new-failure count against the configured threshold.

        Args:
            context: The context to evaluate.

        Returns:
            An `AlertDecision`; `should_alert=False` if no regression
            comparison is present in `context`.
        """
        if context.regression is None:
            _LOGGER.debug("No regression comparison in context; skipping")
            return AlertDecision(
                policy_name=self.name,
                should_alert=False,
                severity="PASS",
                reason="no regression comparison available",
            )

        comparison = context.regression.comparison
        score = comparison.overall_regression_score
        new_failures = len(comparison.new_failures)
        if score >= self._score_threshold or new_failures > 0:
            reason = (
                f"regression score {score:.1%} (threshold {self._score_threshold:.1%}) "
                f"with {new_failures} new failure(s)"
            )
            _LOGGER.info("RegressionAlertPolicy fired: %s", reason)
            return AlertDecision(
                policy_name=self.name,
                should_alert=True,
                severity=self._alert_severity,
                reason=reason,
                details={"regression_score": score, "new_failures": new_failures},
            )
        return AlertDecision(
            policy_name=self.name,
            should_alert=False,
            severity="PASS",
            reason=f"regression score {score:.1%} below threshold {self._score_threshold:.1%}",
        )
