"""Tests for PromptValidator cross-file validation."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest

from veris.prompts.exceptions import DuplicateVersionError, PromptValidationError
from veris.prompts.models import PromptConfig
from veris.prompts.validator import PromptValidator


def _make_config(version: str) -> PromptConfig:
    return PromptConfig(
        version=version,
        created_at=datetime(2026, 1, 1, tzinfo=UTC),
        description="A test prompt.",
        model_name="gpt-4o-mini",
        temperature=0.5,
        max_tokens=64,
        system_prompt="You are a helpful assistant.",
    )


def test_validate_unique_versions_passes_for_distinct_versions() -> None:
    """No error is raised when every config has a distinct version."""
    validator = PromptValidator()
    configs = [_make_config("v1"), _make_config("v2")]

    validator.validate_unique_versions(configs)  # should not raise


def test_validate_unique_versions_raises_for_duplicates() -> None:
    """A DuplicateVersionError is raised when two configs share a version."""
    validator = PromptValidator()
    configs = [_make_config("v1"), _make_config("v1")]

    with pytest.raises(DuplicateVersionError, match="v1"):
        validator.validate_unique_versions(configs)


def test_validate_filename_matches_version_passes(tmp_path: Path) -> None:
    """No error is raised when the filename stem matches the declared version."""
    validator = PromptValidator()
    path = tmp_path / "v1.yaml"
    config = _make_config("v1")

    validator.validate_filename_matches_version(path, config)  # should not raise


def test_validate_filename_matches_version_raises_on_mismatch(tmp_path: Path) -> None:
    """A PromptValidationError is raised when filename and version disagree."""
    validator = PromptValidator()
    path = tmp_path / "v2.yaml"
    config = _make_config("v1")

    with pytest.raises(PromptValidationError, match=r"v2\.yaml"):
        validator.validate_filename_matches_version(path, config)
