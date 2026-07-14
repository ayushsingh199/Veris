"""Shared fixtures and builders for pipeline layer tests.

Uses `FakeTaskHandler` (from `tests.evaluation.conftest`), registered under
its own task name, so pipeline step tests never depend on the real
`email_classification` task, golden dataset, or prompt files on disk.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from tests.evaluation.conftest import FakeTaskHandler
from tests.llm.conftest import write_prompt
from tests.storage.conftest import database, store  # noqa: F401  (re-exported fixtures)
from veris.evaluation.filesystem_artifacts import FileSystemArtifactRepository
from veris.evaluation.models import EvaluationTask
from veris.evaluation.runner import EvaluationRunner
from veris.evaluation.task_registry import register_task_handler
from veris.pipeline.models import PipelineContext
from veris.prompts.loader import PromptLoader
from veris.prompts.yaml_repository import YamlPromptRepository

TASK_NAME = "pipeline_fake_task"

register_task_handler(TASK_NAME, FakeTaskHandler())


def make_task(**overrides: Any) -> EvaluationTask:
    """Build a minimal valid `EvaluationTask` for pipeline tests."""
    data: dict[str, Any] = {
        "task_name": TASK_NAME,
        "description": "pipeline test",
        "provider": "mock",
        "model": "test-model",
        "prompt_version": "v1",
        "metrics": ["accuracy", "latency"],
    }
    data.update(overrides)
    return EvaluationTask.model_validate(data)


def make_context(**overrides: Any) -> PipelineContext:
    """Build a minimal valid `PipelineContext` for pipeline tests."""
    data: dict[str, Any] = {
        "task": make_task(),
        "branch": "feature/x",
        "commit_sha": "abc123",
    }
    data.update(overrides)
    return PipelineContext(**data)


@pytest.fixture
def artifact_repository(tmp_path: Path) -> FileSystemArtifactRepository:
    """A `FileSystemArtifactRepository` isolated under `tmp_path`."""
    return FileSystemArtifactRepository(tmp_path / "artifacts")


@pytest.fixture
def prompt_loader(tmp_path: Path) -> PromptLoader:
    """A `PromptLoader` backed by one `v1` prompt written under `tmp_path`."""
    prompts_dir = tmp_path / "prompts"
    prompts_dir.mkdir(exist_ok=True)
    write_prompt(prompts_dir, "v1.yaml")
    return PromptLoader(YamlPromptRepository(prompts_dir))


@pytest.fixture
def evaluation_runner(
    prompt_loader: PromptLoader, artifact_repository: FileSystemArtifactRepository
) -> EvaluationRunner:
    """An `EvaluationRunner` using the mock LLM provider and isolated storage."""
    return EvaluationRunner(prompt_loader=prompt_loader, artifact_repository=artifact_repository)
