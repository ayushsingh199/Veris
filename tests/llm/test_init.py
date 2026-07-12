"""Tests for the llm package's composition-root factory."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.llm.conftest import write_prompt
from veris.llm import create_default_classifier
from veris.llm.classifier import CustomerSupportClassifier
from veris.llm.config import LLMSettings


def test_create_default_classifier_wires_dependencies(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The factory wires an OpenAIClient and YAML-backed PromptLoader without making calls."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-not-a-real-key")
    prompts_dir = tmp_path / "prompts"
    prompts_dir.mkdir()
    write_prompt(prompts_dir, "v1.yaml")

    classifier = create_default_classifier(LLMSettings(_env_file=None))

    assert isinstance(classifier, CustomerSupportClassifier)
