"""`CostAlertPolicy`: alerts on a run's absolute total estimated cost."""

from __future__ import annotations

from veris.notifications.policies.base import AbsoluteMetricThresholdPolicy


class CostAlertPolicy(AbsoluteMetricThresholdPolicy):
    """Flags a run whose total estimated cost exceeds a warning/critical threshold, in USD."""

    name = "cost_alert"

    def __init__(
        self, *, warning_threshold_usd: float = 1.0, critical_threshold_usd: float = 5.0
    ) -> None:
        """Initialize the policy.

        Args:
            warning_threshold_usd: Total cost, in USD, that triggers WARNING.
            critical_threshold_usd: Total cost, in USD, that triggers CRITICAL.
        """
        super().__init__(
            metric_name="cost",
            direction="increase_is_bad",
            warning_threshold=warning_threshold_usd,
            critical_threshold=critical_threshold_usd,
        )
