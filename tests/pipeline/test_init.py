"""Tests for `create_default_evaluation_pipeline()`."""

from __future__ import annotations

from veris.pipeline import PipelineConfig, create_default_evaluation_pipeline
from veris.pipeline.evaluation_pipeline import EvaluationPipeline
from veris.pipeline.steps import (
    EvaluationStep,
    LoadDatasetStep,
    LoadPromptStep,
    NotificationStep,
    PersistenceStep,
    RegressionStep,
    ReportingStep,
)


def test_composes_all_seven_steps_in_dependency_order() -> None:
    """The default pipeline wires load -> evaluate -> compare -> persist -> report -> notify."""
    evaluation_pipeline = create_default_evaluation_pipeline()

    assert isinstance(evaluation_pipeline, EvaluationPipeline)
    step_types = [type(step) for step in evaluation_pipeline._pipeline._steps]
    assert step_types == [
        LoadPromptStep,
        LoadDatasetStep,
        EvaluationStep,
        RegressionStep,
        PersistenceStep,
        ReportingStep,
        NotificationStep,
    ]


def test_merge_policy_derived_from_config() -> None:
    """The composed EvaluationPipeline's merge policy reflects the given PipelineConfig."""
    config = PipelineConfig()
    config = config.model_copy(
        update={"threshold": config.threshold.model_copy(update={"block_severity": "WARNING"})}
    )
    evaluation_pipeline = create_default_evaluation_pipeline(config)
    decision = evaluation_pipeline._merge_policy.evaluate(branch="main", overall_severity="WARNING")
    assert decision.should_block is True


def test_persistence_step_receives_run_store_and_comparison_repository() -> None:
    """run_store/comparison_repository are threaded into PersistenceStep."""
    evaluation_pipeline = create_default_evaluation_pipeline(
        run_store=None, comparison_repository=None
    )
    persistence_step = evaluation_pipeline._pipeline._steps[4]
    assert isinstance(persistence_step, PersistenceStep)
    assert persistence_step._run_store is None
