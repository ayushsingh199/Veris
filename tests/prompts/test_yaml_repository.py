"""Tests for YamlPromptRepository."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from tests.prompts.conftest import write_prompt_yaml
from veris.prompts.exceptions import (
    DuplicateVersionError,
    PromptNotFoundError,
    PromptParsingError,
    PromptValidationError,
)
from veris.prompts.yaml_repository import YamlPromptRepository


def _v2_data(valid_prompt_data: dict[str, Any]) -> dict[str, Any]:
    data = dict(valid_prompt_data)
    data["version"] = "v2"
    data["created_at"] = "2026-06-01T00:00:00Z"
    return data


def test_get_returns_matching_version(tmp_path: Path, valid_prompt_data: dict[str, Any]) -> None:
    """get() returns the config whose version matches the request."""
    write_prompt_yaml(tmp_path, "v1.yaml", valid_prompt_data)
    write_prompt_yaml(tmp_path, "v2.yaml", _v2_data(valid_prompt_data))
    repository = YamlPromptRepository(tmp_path)

    config = repository.get("v2")

    assert config.version == "v2"


def test_get_raises_not_found_for_missing_version(
    tmp_path: Path, valid_prompt_data: dict[str, Any]
) -> None:
    """get() raises PromptNotFoundError when the version does not exist."""
    write_prompt_yaml(tmp_path, "v1.yaml", valid_prompt_data)
    repository = YamlPromptRepository(tmp_path)

    with pytest.raises(PromptNotFoundError, match="v99"):
        repository.get("v99")


def test_missing_directory_raises_not_found(tmp_path: Path) -> None:
    """Operations against a non-existent directory raise PromptNotFoundError."""
    repository = YamlPromptRepository(tmp_path / "does-not-exist")

    with pytest.raises(PromptNotFoundError):
        repository.list_versions()


def test_empty_directory_raises_not_found(tmp_path: Path) -> None:
    """An existing but empty directory raises PromptNotFoundError."""
    repository = YamlPromptRepository(tmp_path)

    with pytest.raises(PromptNotFoundError):
        repository.get_latest()


def test_list_versions_returns_sorted_versions(
    tmp_path: Path, valid_prompt_data: dict[str, Any]
) -> None:
    """list_versions() returns all versions in numeric order."""
    write_prompt_yaml(tmp_path, "v2.yaml", _v2_data(valid_prompt_data))
    write_prompt_yaml(tmp_path, "v1.yaml", valid_prompt_data)
    repository = YamlPromptRepository(tmp_path)

    assert repository.list_versions() == ["v1", "v2"]


def test_get_latest_returns_most_recent_by_created_at(
    tmp_path: Path, valid_prompt_data: dict[str, Any]
) -> None:
    """get_latest() picks the config with the greatest created_at."""
    write_prompt_yaml(tmp_path, "v1.yaml", valid_prompt_data)
    write_prompt_yaml(tmp_path, "v2.yaml", _v2_data(valid_prompt_data))
    repository = YamlPromptRepository(tmp_path)

    latest = repository.get_latest()

    assert latest.version == "v2"


def test_bad_yaml_raises_parsing_error(tmp_path: Path) -> None:
    """Malformed YAML content raises PromptParsingError."""
    path = tmp_path / "v1.yaml"
    path.write_text("version: v1\n  bad indent: [unterminated\n", encoding="utf-8")
    repository = YamlPromptRepository(tmp_path)

    with pytest.raises(PromptParsingError):
        repository.get("v1")


def test_non_mapping_yaml_raises_parsing_error(tmp_path: Path) -> None:
    """A YAML file whose top level is not a mapping raises PromptParsingError."""
    path = tmp_path / "v1.yaml"
    path.write_text("- just\n- a\n- list\n", encoding="utf-8")
    repository = YamlPromptRepository(tmp_path)

    with pytest.raises(PromptParsingError):
        repository.get("v1")


def test_missing_required_fields_raise_validation_error(
    tmp_path: Path, valid_prompt_data: dict[str, Any]
) -> None:
    """A prompt file missing required fields raises PromptValidationError."""
    incomplete = dict(valid_prompt_data)
    del incomplete["system_prompt"]
    write_prompt_yaml(tmp_path, "v1.yaml", incomplete)
    repository = YamlPromptRepository(tmp_path)

    with pytest.raises(PromptValidationError):
        repository.get("v1")


def test_filename_version_mismatch_raises_validation_error(
    tmp_path: Path, valid_prompt_data: dict[str, Any]
) -> None:
    """A file named 'v2.yaml' declaring version 'v1' fails filename validation."""
    write_prompt_yaml(tmp_path, "v2.yaml", valid_prompt_data)
    repository = YamlPromptRepository(tmp_path)

    with pytest.raises(PromptValidationError):
        repository.get("v1")


def test_duplicate_versions_raise_duplicate_version_error(
    tmp_path: Path, valid_prompt_data: dict[str, Any]
) -> None:
    """Two files declaring the same version raise DuplicateVersionError."""
    write_prompt_yaml(tmp_path, "v1.yaml", valid_prompt_data)
    write_prompt_yaml(tmp_path, "v1.yml", valid_prompt_data)
    repository = YamlPromptRepository(tmp_path)

    with pytest.raises(DuplicateVersionError):
        repository.list_versions()
