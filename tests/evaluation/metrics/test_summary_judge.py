"""Tests for SummaryJudgeMetric.

Uses a dedicated fake LLMClient (rather than MockProvider) so judge scores
are precisely controlled — MockProvider's generic int generator almost
always lands outside the metric's own [0, 10] range, which is realistic
but makes it unsuitable for testing the "successful judging" path directly.
"""

from __future__ import annotations

from pydantic import BaseModel

from tests.evaluation.metrics.conftest import make_failure, make_success, make_task
from veris.evaluation.metrics.summary_judge import SummaryJudgeMetric
from veris.llm.base import CompletionRequest, CompletionResponse, LLMClient
from veris.llm.config import LLMSettings
from veris.llm.exceptions import ProviderError


class _FixedScoreLLMClient(LLMClient):
    """Always constructs the requested response_schema with a fixed score."""

    def __init__(self, score: int) -> None:
        self._score = score
        self.calls: list[CompletionRequest] = []

    @classmethod
    def from_settings(cls, settings: LLMSettings) -> _FixedScoreLLMClient:
        raise NotImplementedError

    async def complete(self, request: CompletionRequest) -> CompletionResponse:
        self.calls.append(request)
        parsed = request.response_schema(score=self._score)
        return CompletionResponse(
            parsed=parsed, input_tokens=5, output_tokens=2, total_tokens=7, latency_ms=1.0
        )


class _AlwaysFailsLLMClient(LLMClient):
    """Always raises a ProviderError."""

    @classmethod
    def from_settings(cls, settings: LLMSettings) -> _AlwaysFailsLLMClient:
        raise NotImplementedError

    async def complete(self, request: CompletionRequest) -> CompletionResponse:
        raise ProviderError("judge unavailable")


class _WrongTypeSchema(BaseModel):
    note: str = "not a judge score"


class _WrongTypeLLMClient(LLMClient):
    """Returns a response parsed into the wrong schema type."""

    @classmethod
    def from_settings(cls, settings: LLMSettings) -> _WrongTypeLLMClient:
        raise NotImplementedError

    async def complete(self, request: CompletionRequest) -> CompletionResponse:
        return CompletionResponse(
            parsed=_WrongTypeSchema(),
            input_tokens=5,
            output_tokens=2,
            total_tokens=7,
            latency_ms=1.0,
        )


async def test_perfect_score_normalizes_to_one() -> None:
    """A judge score of 10 normalizes to a metric value of 1.0."""
    predictions = [
        make_success("r1", expected={"summary": "ref"}, actual={"summary": "cand"}),
    ]
    metric = SummaryJudgeMetric(llm_client=_FixedScoreLLMClient(score=10))

    result = await metric.evaluate(predictions, task=make_task())

    assert result.value == 1.0
    assert result.details == {"judged_count": 1, "average_raw_score": 10.0}


async def test_zero_score_normalizes_to_zero() -> None:
    """A judge score of 0 normalizes to a metric value of 0.0."""
    predictions = [make_success("r1", expected={"summary": "ref"}, actual={"summary": "cand"})]
    metric = SummaryJudgeMetric(llm_client=_FixedScoreLLMClient(score=0))

    result = await metric.evaluate(predictions, task=make_task())

    assert result.value == 0.0


async def test_predictions_without_summaries_are_skipped() -> None:
    """Predictions missing an expected or actual summary are not judged."""
    predictions = [
        make_success("r1", expected={"category": "billing"}, actual={"category": "billing"}),
    ]
    metric = SummaryJudgeMetric(llm_client=_FixedScoreLLMClient(score=8))

    result = await metric.evaluate(predictions, task=make_task())

    assert result.details["judged_count"] == 0


async def test_failed_predictions_are_skipped() -> None:
    """A prediction with no actual_output (a failed prediction) is not judged."""
    predictions = [make_failure("r1", expected={"summary": "ref"})]
    metric = SummaryJudgeMetric(llm_client=_FixedScoreLLMClient(score=8))

    result = await metric.evaluate(predictions, task=make_task())

    assert result.details["judged_count"] == 0


async def test_judge_failure_is_skipped_not_raised() -> None:
    """A failing judge call is skipped, not propagated as an exception."""
    predictions = [make_success("r1", expected={"summary": "ref"}, actual={"summary": "cand"})]
    metric = SummaryJudgeMetric(llm_client=_AlwaysFailsLLMClient())

    result = await metric.evaluate(predictions, task=make_task())

    assert result.value == 0.0
    assert result.details == {"judged_count": 0}


async def test_wrong_parsed_type_is_skipped() -> None:
    """A judge response parsed into the wrong schema type is skipped."""
    predictions = [make_success("r1", expected={"summary": "ref"}, actual={"summary": "cand"})]
    metric = SummaryJudgeMetric(llm_client=_WrongTypeLLMClient())

    result = await metric.evaluate(predictions, task=make_task())

    assert result.details["judged_count"] == 0


async def test_judge_model_defaults_to_task_model() -> None:
    """The judge call uses task.model when no judge_model override is configured."""
    predictions = [make_success("r1", expected={"summary": "ref"}, actual={"summary": "cand"})]
    client = _FixedScoreLLMClient(score=7)
    metric = SummaryJudgeMetric(llm_client=client)

    await metric.evaluate(predictions, task=make_task(model="primary-model"))

    assert client.calls[0].model == "primary-model"


async def test_judge_model_override_from_configuration() -> None:
    """task.configuration['judge_model'] overrides task.model for the judge call."""
    predictions = [make_success("r1", expected={"summary": "ref"}, actual={"summary": "cand"})]
    client = _FixedScoreLLMClient(score=7)
    metric = SummaryJudgeMetric(llm_client=client)

    await metric.evaluate(
        predictions,
        task=make_task(model="primary-model", configuration={"judge_model": "judge-model"}),
    )

    assert client.calls[0].model == "judge-model"


async def test_averages_across_multiple_predictions() -> None:
    """The raw average is computed across all judged predictions."""
    predictions = [
        make_success("r1", expected={"summary": "a"}, actual={"summary": "b"}),
        make_success("r2", expected={"summary": "c"}, actual={"summary": "d"}),
    ]
    metric = SummaryJudgeMetric(llm_client=_FixedScoreLLMClient(score=6))

    result = await metric.evaluate(predictions, task=make_task())

    assert result.details["average_raw_score"] == 6.0
    assert result.details["judged_count"] == 2
