"""The regression engine: resolves a baseline, diffs it against a candidate,
runs configured rules, and produces a `RegressionResult`.

`RegressionEngine` knows nothing about email classification — it only
depends on `ArtifactRepository` (Phase 5), `BaselineStrategy`, `DiffEngine`,
and `RegressionRule` instances, all injected via constructor.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime

from veris.evaluation.artifacts import ArtifactRepository
from veris.regression.baseline.base import BaselineStrategy
from veris.regression.diff import DiffEngine
from veris.regression.reports import RegressionResult, RegressionSummary, RuleResult
from veris.regression.results import RunComparison
from veris.regression.rules.base import RegressionRule
from veris.regression.severity import combine_severities

_LOGGER = logging.getLogger(__name__)


class RegressionEngine:
    """Compares a candidate run against a resolved baseline and evaluates regression rules."""

    def __init__(
        self,
        *,
        artifact_repository: ArtifactRepository,
        baseline_strategy: BaselineStrategy,
        rules: list[RegressionRule],
        diff_engine: DiffEngine | None = None,
    ) -> None:
        """Initialize the engine.

        Args:
            artifact_repository: Loads baseline and candidate run artifacts.
            baseline_strategy: Resolves which run to compare the candidate against.
            rules: The regression rules to evaluate against the comparison.
            diff_engine: Computes the diff between two runs. Defaults to a new `DiffEngine`.
        """
        self._artifact_repository = artifact_repository
        self._baseline_strategy = baseline_strategy
        self._rules = rules
        self._diff_engine = diff_engine or DiffEngine()

    def compare(self, *, task_name: str, candidate_run_id: str) -> RegressionResult:
        """Compare a candidate run against its resolved baseline.

        Args:
            task_name: The task both the baseline and candidate belong to.
            candidate_run_id: The run id to evaluate for regressions.

        Returns:
            The full `RegressionResult`, including the diff and every rule's outcome.

        Raises:
            BaselineNotFoundError: If no suitable baseline can be resolved.
            ArtifactNotFoundError: If the candidate run's artifacts are missing.
        """
        _LOGGER.info(
            "Starting regression comparison: task=%s candidate=%s", task_name, candidate_run_id
        )
        baseline_reference = self._baseline_strategy.resolve(
            task_name=task_name, candidate_run_id=candidate_run_id
        )
        _LOGGER.info(
            "Resolved baseline via %s: run_id=%s",
            baseline_reference.strategy_name,
            baseline_reference.resolved_run_id,
        )

        baseline = self._artifact_repository.load_result(baseline_reference.resolved_run_id)
        candidate = self._artifact_repository.load_result(candidate_run_id)
        comparison = self._diff_engine.diff(baseline, candidate)

        rule_results = self._evaluate_rules(comparison)
        overall_severity = combine_severities([result.severity for result in rule_results])
        rules_passed = sum(1 for result in rule_results if result.passed)

        summary = RegressionSummary(
            baseline_run_id=baseline.run_id,
            candidate_run_id=candidate.run_id,
            task_name=task_name,
            overall_severity=overall_severity,
            rules_passed=rules_passed,
            rules_failed=len(rule_results) - rules_passed,
            overall_regression_score=comparison.overall_regression_score,
            compared_at=datetime.now(UTC),
        )
        _LOGGER.info(
            "Regression comparison complete: task=%s candidate=%s severity=%s",
            task_name,
            candidate_run_id,
            overall_severity,
        )
        return RegressionResult(comparison=comparison, rule_results=rule_results, summary=summary)

    def _evaluate_rules(self, comparison: RunComparison) -> list[RuleResult]:
        """Evaluate every configured rule, skipping (and logging) any that fail.

        Args:
            comparison: The `RunComparison` to evaluate each rule against.

        Returns:
            The `RuleResult` for every rule that evaluated successfully.
        """
        results: list[RuleResult] = []
        for rule in self._rules:
            try:
                result = rule.evaluate(comparison)
            except Exception:
                _LOGGER.exception("Regression rule failed and was skipped: rule=%s", rule.name)
                continue
            results.append(result)
        return results
