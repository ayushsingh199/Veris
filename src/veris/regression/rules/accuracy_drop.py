"""Rule: flags a drop in accuracy (or a configured accuracy-like metric)."""

from __future__ import annotations

from veris.regression.rules.base import ThresholdMetricRule
from veris.regression.rules.registry import register_rule


class AccuracyDropRule(ThresholdMetricRule):
    """Flags the candidate run if accuracy dropped past a threshold vs. the baseline."""

    name = "accuracy_drop"

    def __init__(
        self,
        *,
        metric_name: str = "accuracy",
        warning_threshold: float = 0.02,
        critical_threshold: float = 0.05,
    ) -> None:
        """Initialize the rule.

        Args:
            metric_name: Which metric to check. Defaults to 'accuracy'.
            warning_threshold: Minimum accuracy drop that triggers WARNING.
            critical_threshold: Minimum accuracy drop that triggers CRITICAL.
        """
        super().__init__(
            metric_name=metric_name,
            direction="decrease_is_bad",
            warning_threshold=warning_threshold,
            critical_threshold=critical_threshold,
        )


register_rule("accuracy_drop", AccuracyDropRule)
