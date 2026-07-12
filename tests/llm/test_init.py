"""Tests for the llm package's composition-root factory."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.llm.conftest import write_prompt
from veris.llm import create_default_classifier
from veris.llm.classifier import CustomerSupportClassifier
from veris.llm.config import LLMSettings
from veris.llm.providers.mock import MockProvider


def test_create_default_classifier_defaults_to_mock_provider(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """With no provider configured, the factory wires a MockProvider — no API key needed."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    prompts_dir = tmp_path / "prompts"
    prompts_dir.mkdir()
    write_prompt(prompts_dir, "v1.yaml")

    classifier = create_default_classifier(LLMSettings(_env_file=None))

    assert isinstance(classifier, CustomerSupportClassifier)
    assert isinstance(classifier._llm_client, MockProvider)


def test_create_default_classifier_can_be_pointed_at_openai(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Setting provider='openai' wires an OpenAIProvider without making a call."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-not-a-real-key")
    prompts_dir = tmp_path / "prompts"
    prompts_dir.mkdir()
    write_prompt(prompts_dir, "v1.yaml")

    classifier = create_default_classifier(LLMSettings(_env_file=None, provider="openai"))

    assert isinstance(classifier, CustomerSupportClassifier)
