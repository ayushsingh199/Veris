"""Regression analysis engine: detects regressions between evaluation runs.

Operates entirely on artifacts produced by `veris.evaluation` (Phase 5) —
it never recomputes a metric, and it never knows email classification
exists. See `docs/architecture/regression-engine.md` for a diagram.
"""

from __future__ import annotations

from veris.evaluation.artifacts import ArtifactRepository
from veris.evaluation.filesystem_artifacts import FileSystemArtifactRepository
from veris.regression.baseline import (
    BaselineStrategy,
    BestAccuracyStrategy,
    LatestSuccessfulRunStrategy,
    NamedBaselineStrategy,
    PreviousRunStrategy,
    SpecificRunStrategy,
)
from veris.regression.diff import DiffEngine
from veris.regression.engine import RegressionEngine
from veris.regression.exceptions import (
    BaselineNotFoundError,
    RegressionError,
    RuleNotRegisteredError,
    RunNotFoundError,
    UnknownSeverityError,
)
from veris.regression.history import ArtifactRunHistoryRepository
from veris.regression.models import BaselineReference, RunHistory, RunMetadata
from veris.regression.reports import (
    ComparisonManifest,
    RegressionResult,
    RegressionSummary,
    RuleResult,
)
from veris.regression.repository import ComparisonRepository, RunHistoryRepository
from veris.regression.results import MetricDelta, PredictionDelta, RunComparison
from veris.regression.rules import (
    AccuracyDropRule,
    CostIncreaseRule,
    LatencyIncreaseRule,
    RegressionRule,
    SummaryScoreDropRule,
    TokenSpikeRule,
    get_rule_class,
    list_rules,
    register_rule,
)
from veris.regression.severity import (
    combine_severities,
    get_severity_rank,
    list_severities,
    register_severity,
)

__all__ = [
    "AccuracyDropRule",
    "ArtifactRunHistoryRepository",
    "BaselineNotFoundError",
    "BaselineReference",
    "BaselineStrategy",
    "BestAccuracyStrategy",
    "ComparisonManifest",
    "ComparisonRepository",
    "CostIncreaseRule",
    "DiffEngine",
    "LatencyIncreaseRule",
    "LatestSuccessfulRunStrategy",
    "MetricDelta",
    "NamedBaselineStrategy",
    "PredictionDelta",
    "PreviousRunStrategy",
    "RegressionEngine",
    "RegressionError",
    "RegressionResult",
    "RegressionRule",
    "RegressionSummary",
    "RuleNotRegisteredError",
    "RuleResult",
    "RunComparison",
    "RunHistory",
    "RunHistoryRepository",
    "RunMetadata",
    "RunNotFoundError",
    "SpecificRunStrategy",
    "SummaryScoreDropRule",
    "TokenSpikeRule",
    "UnknownSeverityError",
    "combine_severities",
    "create_default_regression_engine",
    "get_rule_class",
    "get_severity_rank",
    "list_rules",
    "list_severities",
    "register_rule",
    "register_severity",
]


def create_default_regression_engine(
    artifact_repository: ArtifactRepository | None = None,
    history_repository: RunHistoryRepository | None = None,
) -> RegressionEngine:
    """Compose a `RegressionEngine` with sensible, zero-config defaults.

    Wires `PreviousRunStrategy` as the baseline strategy and all five
    built-in rules with their default thresholds.

    Args:
        artifact_repository: Where to load run artifacts from. Defaults to
            `FileSystemArtifactRepository()` (reads from `./artifacts`).
        history_repository: Where to resolve run history from. Defaults to
            an `ArtifactRunHistoryRepository` wrapping `artifact_repository`.

    Returns:
        A ready-to-use `RegressionEngine`.
    """
    resolved_artifact_repository = artifact_repository or FileSystemArtifactRepository()
    resolved_history_repository = history_repository or ArtifactRunHistoryRepository(
        resolved_artifact_repository
    )
    return RegressionEngine(
        artifact_repository=resolved_artifact_repository,
        baseline_strategy=PreviousRunStrategy(resolved_history_repository),
        rules=[
            AccuracyDropRule(),
            LatencyIncreaseRule(),
            CostIncreaseRule(),
            SummaryScoreDropRule(),
            TokenSpikeRule(),
        ],
    )
