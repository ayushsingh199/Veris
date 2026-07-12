"""Rule: flags an increase in total estimated cost."""

from __future__ import annotations

from veris.regression.rules.base import ThresholdMetricRule
from veris.regression.rules.registry import register_rule


class CostIncreaseRule(ThresholdMetricRule):
    """Flags the candidate run if cost increased past a threshold vs. the baseline."""

    name = "cost_increase"

    def __init__(
        self,
        *,
        metric_name: str = "cost",
        warning_threshold: float = 0.01,
        critical_threshold: float = 0.05,
    ) -> None:
        """Initialize the rule.

        Args:
            metric_name: Which metric to check. Defaults to 'cost'.
            warning_threshold: Minimum USD cost increase that triggers WARNING.
            critical_threshold: Minimum USD cost increase that triggers CRITICAL.
        """
        super().__init__(
            metric_name=metric_name,
            direction="increase_is_bad",
            warning_threshold=warning_threshold,
            critical_threshold=critical_threshold,
        )


register_rule("cost_increase", CostIncreaseRule)
