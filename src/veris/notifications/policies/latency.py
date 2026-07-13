"""`LatencyAlertPolicy`: alerts on a run's absolute average latency."""

from __future__ import annotations

from veris.notifications.policies.base import AbsoluteMetricThresholdPolicy


class LatencyAlertPolicy(AbsoluteMetricThresholdPolicy):
    """Flags a run whose average latency exceeds a warning/critical threshold, in milliseconds."""

    name = "latency_alert"

    def __init__(
        self, *, warning_threshold_ms: float = 1000.0, critical_threshold_ms: float = 3000.0
    ) -> None:
        """Initialize the policy.

        Args:
            warning_threshold_ms: Average latency, in milliseconds, that triggers WARNING.
            critical_threshold_ms: Average latency, in milliseconds, that triggers CRITICAL.
        """
        super().__init__(
            metric_name="latency",
            direction="increase_is_bad",
            warning_threshold=warning_threshold_ms,
            critical_threshold=critical_threshold_ms,
        )
