"""Rule results section: the individual verdict of every regression rule."""

from __future__ import annotations

import logging

from veris.regression.reports import RegressionResult
from veris.reporting.formatting import pass_fail_badge, severity_badge
from veris.reporting.view_models.sections import RuleResultRowVM, RuleResultsSection

_LOGGER = logging.getLogger(__name__)


def build_rule_results_section(regression: RegressionResult | None) -> RuleResultsSection | None:
    """Build the report's rule results section.

    Args:
        regression: A baseline-vs-candidate comparison for this run, if any.

    Returns:
        The populated `RuleResultsSection`, or None if no rules were evaluated.
    """
    if regression is None or not regression.rule_results:
        _LOGGER.debug("No rule results available; skipping rule results section")
        return None

    rows = [
        RuleResultRowVM(
            rule_name=rule.rule_name,
            severity_badge=severity_badge(rule.severity),
            pass_fail_badge=pass_fail_badge(rule.passed),
            message=rule.message,
        )
        for rule in regression.rule_results
    ]
    _LOGGER.debug("Built rule results section: rules=%d", len(rows))
    return RuleResultsSection(rows=rows)
