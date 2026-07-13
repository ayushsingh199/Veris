"""`SeverityAlertPolicy`: alerts based on the regression engine's own severity verdict.

Distinct from `RegressionAlertPolicy`: this policy trusts whatever
severity the regression rules already computed (`RegressionSummary.overall_severity`)
rather than independently judging the comparison's magnitude.
"""

from __future__ import annotations

import logging

from veris.notifications.policies.base import (
    AlertContext,
    AlertDecision,
    AlertPolicy,
    validate_severity_name,
)
from veris.regression.severity import get_severity_rank

_LOGGER = logging.getLogger(__name__)


class SeverityAlertPolicy(AlertPolicy):
    """Alerts when a comparison's overall severity meets or exceeds a minimum threshold."""

    name = "severity_alert"

    def __init__(self, *, min_severity: str = "WARNING") -> None:
        """Initialize the policy.

        Args:
            min_severity: The minimum severity (by registered rank) that triggers an alert.

        Raises:
            ValueError: If `min_severity` is not a registered severity.
        """
        self._min_severity = validate_severity_name(min_severity)

    def evaluate(self, context: AlertContext) -> AlertDecision:
        """Compare the comparison's overall severity against the configured minimum.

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

        severity = context.regression.summary.overall_severity
        should_alert = get_severity_rank(severity) >= get_severity_rank(self._min_severity)
        if should_alert:
            reason = f"comparison severity {severity} meets minimum {self._min_severity}"
            _LOGGER.info("SeverityAlertPolicy fired: %s", reason)
            return AlertDecision(
                policy_name=self.name, should_alert=True, severity=severity, reason=reason
            )
        return AlertDecision(
            policy_name=self.name,
            should_alert=False,
            severity="PASS",
            reason=f"comparison severity {severity} below minimum {self._min_severity}",
        )
