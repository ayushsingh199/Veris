"""Shared fixtures and helpers for prompt versioning tests."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import yaml


@pytest.fixture
def valid_prompt_data() -> dict[str, Any]:
    """Return a minimal, valid set of `PromptConfig` field values."""
    return {
        "version": "v1",
        "created_at": "2026-01-01T00:00:00Z",
        "description": "A test prompt.",
        "model_name": "gpt-4o-mini",
        "temperature": 0.5,
        "max_tokens": 128,
        "system_prompt": "You are a helpful assistant.",
        "few_shot_examples": [{"input": "hi", "output": "hello"}],
    }


def write_prompt_yaml(directory: Path, filename: str, data: dict[str, Any]) -> Path:
    """Write `data` as a YAML prompt file under `directory`.

    Args:
        directory: Destination directory, must already exist.
        filename: File name, e.g. 'v1.yaml'.
        data: Mapping to serialize as YAML.

    Returns:
        The path to the written file.
    """
    path = directory / filename
    path.write_text(yaml.safe_dump(data), encoding="utf-8")
    return path
