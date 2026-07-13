"""`AlertEvaluator`: runs every configured `AlertPolicy` and combines their verdicts.

Mirrors `RegressionEngine._evaluate_rules` from Phase 6: a policy that
raises is logged and skipped, never aborting the others, and the overall
severity is computed with the same `combine_severities()` rank registry
used everywhere else in Veris.
"""

from __future__ import annotations

import logging

from veris.notifications.policies.base import AlertContext, AlertDecision, AlertPolicy
from veris.regression.severity import combine_severities

_LOGGER = logging.getLogger(__name__)


class AlertEvaluator:
    """Evaluates a fixed set of `AlertPolicy` instances against one `AlertContext`."""

    def __init__(self, policies: list[AlertPolicy]) -> None:
        """Initialize the evaluator.

        Args:
            policies: Every policy to evaluate, in order.
        """
        self._policies = policies

    def evaluate(self, context: AlertContext) -> list[AlertDecision]:
        """Evaluate every policy against `context`, isolating failures.

        Args:
            context: The run (and optional regression/drift) data to evaluate.

        Returns:
            One `AlertDecision` per policy that evaluated successfully —
            a policy that raises is logged and omitted, not fatal to the others.
        """
        decisions: list[AlertDecision] = []
        for policy in self._policies:
            try:
                decision = policy.evaluate(context)
            except Exception:
                _LOGGER.exception("Alert policy failed and was skipped: policy=%s", policy.name)
                continue
            decisions.append(decision)
        _LOGGER.info(
            "Evaluated %d/%d alert policies; %d fired",
            len(decisions),
            len(self._policies),
            sum(1 for d in decisions if d.should_alert),
        )
        return decisions

    def overall_severity(self, decisions: list[AlertDecision]) -> str:
        """Combine every alerting decision's severity into one overall verdict.

        Args:
            decisions: The decisions to combine, typically from `evaluate()`.

        Returns:
            The highest-ranked severity among decisions with
            `should_alert=True`, or `'PASS'` if none fired.
        """
        return combine_severities([d.severity for d in decisions if d.should_alert])
