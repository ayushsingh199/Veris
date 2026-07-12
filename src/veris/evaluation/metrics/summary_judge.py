"""LLM-as-judge metric: scores how well a predicted summary matches the
expected summary.

Uses the same `LLMClient` the run's predictions used, so it works with any
registered provider — including the deterministic `MockProvider`, which is
why this metric never needs a real API call in tests.
"""

from __future__ import annotations

import logging

from pydantic import BaseModel, Field

from veris.evaluation.metrics.base import Metric
from veris.evaluation.metrics.registry import register_metric
from veris.evaluation.models import EvaluationTask, PredictionRecord
from veris.evaluation.results import MetricResult
from veris.llm.base import CompletionRequest
from veris.llm.exceptions import LLMError

_LOGGER = logging.getLogger(__name__)
_MAX_SCORE = 10
_JUDGE_TEMPERATURE = 0.0
_JUDGE_MAX_TOKENS = 16


class _JudgeScore(BaseModel):
    """The structured output a judge LLM call must produce."""

    score: int = Field(
        ge=0, le=_MAX_SCORE, description="Similarity score, 0 (unrelated) to 10 (equivalent)."
    )


class SummaryJudgeMetric(Metric):
    """Average LLM-judged summary similarity, normalized to `[0.0, 1.0]`."""

    name = "summary_judge"

    async def evaluate(
        self, predictions: list[PredictionRecord], *, task: EvaluationTask
    ) -> MetricResult:
        """Judge every prediction's summary against its expected summary.

        Args:
            predictions: Every prediction produced by the run.
            task: The evaluation task; `task.configuration['judge_model']`
                overrides `task.model` for the judge call if present.

        Returns:
            A `MetricResult` whose value is the average judge score,
            normalized to `[0.0, 1.0]`.
        """
        judge_model = task.configuration.get("judge_model", task.model)
        scores: list[int] = []
        for prediction in predictions:
            score = await self._judge_one(prediction, judge_model)
            if score is not None:
                scores.append(score)

        if not scores:
            _LOGGER.warning("No predictions could be judged for summary_judge metric")
            return MetricResult(metric_name=self.name, value=0.0, details={"judged_count": 0})

        average_raw = sum(scores) / len(scores)
        _LOGGER.info(
            "Summary judge average: %.2f/%d over %d predictions",
            average_raw,
            _MAX_SCORE,
            len(scores),
        )
        return MetricResult(
            metric_name=self.name,
            value=average_raw / _MAX_SCORE,
            details={"judged_count": len(scores), "average_raw_score": average_raw},
        )

    async def _judge_one(self, prediction: PredictionRecord, judge_model: str) -> int | None:
        """Score one prediction's summary, or return None if it can't be judged.

        Args:
            prediction: The prediction to judge.
            judge_model: The model identifier to use for the judge call.

        Returns:
            An integer score in `[0, 10]`, or None if the prediction has no
            summary to judge or the judge call fails.
        """
        if prediction.actual_output is None:
            return None
        expected_summary = prediction.expected_output.get("summary")
        actual_summary = prediction.actual_output.get("summary")
        if not expected_summary or not actual_summary:
            return None

        request = CompletionRequest(
            system_prompt=(
                "You are grading whether a candidate summary captures the same "
                "meaning as a reference summary. Respond with a single integer "
                "score from 0 (completely different) to 10 (equivalent meaning)."
            ),
            user_prompt=f"Reference summary: {expected_summary}\nCandidate summary: {actual_summary}",
            model=judge_model,
            temperature=_JUDGE_TEMPERATURE,
            max_tokens=_JUDGE_MAX_TOKENS,
            response_schema=_JudgeScore,
        )
        try:
            response = await self._llm_client.complete(request)
        except LLMError:
            _LOGGER.warning("Judge call failed for record_id=%s", prediction.record_id)
            return None

        if not isinstance(response.parsed, _JudgeScore):
            return None
        return response.parsed.score


register_metric("summary_judge", SummaryJudgeMetric)
