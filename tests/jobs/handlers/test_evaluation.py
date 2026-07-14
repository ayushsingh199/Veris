"""Tests for the evaluation job handler.

`run_evaluation_job` always builds its own `EvaluationRunner()` with
defaults (no injection point — that's the point of a job handler: it runs
the same way a real worker process would), so isolation comes from
`chdir`-ing into a `tmp_path` seeded with a fake prompt, exactly like
`tests/api/conftest.py` documents doing for its own end-to-end tests.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.llm.conftest import write_prompt
from tests.pipeline.conftest import TASK_NAME
from veris.jobs.handlers.evaluation import run_evaluation_job


@pytest.fixture(autouse=True)
def _isolated_cwd(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Run each test from an isolated tmp_path with a v1 prompt seeded."""
    prompts_dir = tmp_path / "prompts"
    prompts_dir.mkdir()
    write_prompt(prompts_dir, "v1.yaml")
    monkeypatch.chdir(tmp_path)


async def test_run_evaluation_job_returns_the_run_id_and_metrics() -> None:
    """A successful evaluation job returns its run_id and metric values."""
    outcome = await run_evaluation_job(
        {
            "task_name": TASK_NAME,
            "model": "test-model",
            "metrics": ["accuracy", "latency"],
            "prompt_version": "v1",
        }
    )
    assert "run_id" in outcome
    assert "accuracy" in outcome["metrics"]
    assert "latency" in outcome["metrics"]


async def test_run_evaluation_job_defaults_provider_to_mock() -> None:
    """No provider in the payload defaults to the mock LLM provider."""
    outcome = await run_evaluation_job(
        {"task_name": TASK_NAME, "model": "test-model", "metrics": ["accuracy"]}
    )
    assert "run_id" in outcome


async def test_run_evaluation_job_raises_key_error_for_a_missing_required_field() -> None:
    """A payload missing a required field (model) raises KeyError, not a silent no-op."""
    with pytest.raises(KeyError):
        await run_evaluation_job({"task_name": TASK_NAME, "metrics": ["accuracy"]})
