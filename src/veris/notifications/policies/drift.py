"""`DriftAlertPolicy`: alerts on a sustained, gradual degradation trend."""

from __future__ import annotations

import logging

from veris.notifications.policies.base import (
    AlertContext,
    AlertDecision,
    AlertPolicy,
    validate_severity_name,
)

_LOGGER = logging.getLogger(__name__)


class DriftAlertPolicy(AlertPolicy):
    """Alerts when a `DriftEngine` analysis flags gradual degradation.

    The only policy that reads `context.drift` — every other policy
    reacts to a single run or a single comparison; this one reacts to a
    trend across many runs.
    """

    name = "drift_alert"

    def __init__(self, *, alert_severity: str = "WARNING") -> None:
        """Initialize the policy.

        Args:
            alert_severity: The severity to report when this policy fires.

        Raises:
            ValueError: If `alert_severity` is not a registered severity.
        """
        self._alert_severity = validate_severity_name(alert_severity)

    def evaluate(self, context: AlertContext) -> AlertDecision:
        """Check whether the supplied drift analysis flags gradual degradation.

        Args:
            context: The context to evaluate.

        Returns:
            An `AlertDecision`; `should_alert=False` if no drift analysis
            is present in `context`, or the trend isn't degrading past
            its configured threshold.
        """
        if context.drift is None:
            _LOGGER.debug("No drift analysis in context; skipping")
            return AlertDecision(
                policy_name=self.name,
                should_alert=False,
                severity="PASS",
                reason="no drift analysis available",
            )

        drift = context.drift
        if drift.is_degrading:
            change = drift.percent_change if drift.percent_change is not None else 0.0
            reason = (
                f"{drift.metric_name} degrading {change:+.1%} over the last "
                f"{drift.window_size} runs (vs. the previous {drift.window_size})"
            )
            _LOGGER.info("DriftAlertPolicy fired: %s", reason)
            return AlertDecision(
                policy_name=self.name,
                should_alert=True,
                severity=self._alert_severity,
                reason=reason,
                details={
                    "metric_name": drift.metric_name,
                    "percent_change": drift.percent_change,
                    "window_size": drift.window_size,
                },
            )
        return AlertDecision(
            policy_name=self.name,
            should_alert=False,
            severity="PASS",
            reason=f"{drift.metric_name} trend is {drift.trend}",
        )
