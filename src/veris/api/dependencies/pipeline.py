"""DI provider for the `EvaluationPipeline`."""

from __future__ import annotations

from fastapi import Request

from veris.pipeline.evaluation_pipeline import EvaluationPipeline


def get_evaluation_pipeline(request: Request) -> EvaluationPipeline:
    """Return the app's composed `EvaluationPipeline`.

    Args:
        request: The current request, used only to reach `app.state`.

    Returns:
        The `EvaluationPipeline` built at app startup.
    """
    pipeline: EvaluationPipeline = request.app.state.evaluation_pipeline
    return pipeline
