"""CI/CD Integration and SCM Platform: evaluates PRs, detects regressions, and reports back.

`EvaluationPipeline` composes every existing subsystem — `veris.evaluation`,
`veris.regression`, `veris.reporting`, `veris.notifications`,
`veris.storage` — into one ordered run via `Pipeline` and its seven
`PipelineStep`s (see `veris.pipeline.steps`). Nothing here recomputes a
metric, a regression rule, a chart, or a notification; the pipeline only
orchestrates. SCM reporting (`veris.pipeline.scm`) and Markdown rendering
(`veris.pipeline.markdown`) are deliberately *not* pipeline steps — they are
composed by the CLI (`veris.pipeline.__main__`) directly from a
`PipelineResult`, which is what keeps this package CI-provider and
SCM-provider agnostic: neither `Pipeline` nor `EvaluationPipeline` imports
anything from `veris.pipeline.scm`.
"""

from __future__ import annotations

import logging

from veris.pipeline.config import (
    ArtifactRetentionConfig,
    BranchRuleConfig,
    CachingConfig,
    NotificationBehaviorConfig,
    PipelineConfig,
    ThresholdConfig,
    TriggerConfig,
)
from veris.pipeline.evaluation_pipeline import EvaluationPipeline
from veris.pipeline.exceptions import MissingStepOutputError, PipelineError
from veris.pipeline.merge_policy import MergeDecision, MergePolicy
from veris.pipeline.models import (
    ExitCode,
    PipelineContext,
    PipelineResult,
    PipelineStatus,
    StepResult,
)
from veris.pipeline.pipeline import Pipeline
from veris.pipeline.step import PipelineStep
from veris.pipeline.steps import (
    EvaluationStep,
    LoadDatasetStep,
    LoadPromptStep,
    NotificationStep,
    PersistenceStep,
    RegressionStep,
    ReportingStep,
)
from veris.regression.repository import ComparisonRepository
from veris.storage.run_store import RunStore

_LOGGER = logging.getLogger(__name__)

__all__ = [
    "ArtifactRetentionConfig",
    "BranchRuleConfig",
    "CachingConfig",
    "EvaluationPipeline",
    "EvaluationStep",
    "ExitCode",
    "LoadDatasetStep",
    "LoadPromptStep",
    "MergeDecision",
    "MergePolicy",
    "MissingStepOutputError",
    "NotificationBehaviorConfig",
    "NotificationStep",
    "PersistenceStep",
    "Pipeline",
    "PipelineConfig",
    "PipelineContext",
    "PipelineError",
    "PipelineResult",
    "PipelineStatus",
    "PipelineStep",
    "RegressionStep",
    "ReportingStep",
    "StepResult",
    "ThresholdConfig",
    "TriggerConfig",
    "create_default_evaluation_pipeline",
]


def create_default_evaluation_pipeline(
    config: PipelineConfig | None = None,
    *,
    run_store: RunStore | None = None,
    comparison_repository: ComparisonRepository | None = None,
) -> EvaluationPipeline:
    """Compose a ready-to-use `EvaluationPipeline` with sensible, zero-config defaults.

    Wires all seven steps in dependency order — load, evaluate, compare,
    persist, report, notify — and a `MergePolicy` derived from `config`.

    Args:
        config: Declarative workflow configuration. Defaults to `PipelineConfig()`.
        run_store: Where `PersistenceStep` saves runs. If `None`, persistence
            is skipped and the pipeline still runs end-to-end.
        comparison_repository: Where `PersistenceStep` saves comparisons.
            Typically the same object as `run_store`.

    Returns:
        A ready-to-use `EvaluationPipeline`.
    """
    resolved_config = config or PipelineConfig()
    steps: list[PipelineStep] = [
        LoadPromptStep(),
        LoadDatasetStep(),
        EvaluationStep(),
        RegressionStep(),
        PersistenceStep(run_store=run_store, comparison_repository=comparison_repository),
        ReportingStep(),
        NotificationStep(),
    ]
    pipeline = Pipeline(steps)
    merge_policy = resolved_config.to_merge_policy()
    _LOGGER.info("Created default evaluation pipeline: steps=%d", len(steps))
    return EvaluationPipeline(pipeline, merge_policy)
