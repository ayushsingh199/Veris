"""Tests for PromptLoader: caching, delegation, logging, and error propagation."""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock

import pytest

from tests.prompts.conftest import write_prompt_yaml
from veris.prompts.exceptions import PromptNotFoundError
from veris.prompts.loader import PromptLoader
from veris.prompts.models import PromptConfig
from veris.prompts.repository import PromptRepository
from veris.prompts.yaml_repository import YamlPromptRepository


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


def test_load_returns_config_from_repository() -> None:
    """load() returns whatever the repository provides for that version."""
    repository = MagicMock(spec=PromptRepository)
    repository.get.return_value = _make_config("v1")
    loader = PromptLoader(repository)

    config = loader.load("v1")

    assert config.version == "v1"
    repository.get.assert_called_once_with("v1")


def test_load_caches_result_across_calls() -> None:
    """A second load() for the same version does not hit the repository again."""
    repository = MagicMock(spec=PromptRepository)
    repository.get.return_value = _make_config("v1")
    loader = PromptLoader(repository)

    first = loader.load("v1")
    second = loader.load("v1")

    assert first is second
    repository.get.assert_called_once_with("v1")


def test_load_different_versions_each_hit_repository() -> None:
    """Distinct versions are cached independently."""
    repository = MagicMock(spec=PromptRepository)
    repository.get.side_effect = [_make_config("v1"), _make_config("v2")]
    loader = PromptLoader(repository)

    loader.load("v1")
    loader.load("v2")

    assert repository.get.call_count == 2


def test_load_propagates_not_found_error() -> None:
    """PromptNotFoundError from the repository is not swallowed."""
    repository = MagicMock(spec=PromptRepository)
    repository.get.side_effect = PromptNotFoundError("no such version")
    loader = PromptLoader(repository)

    with pytest.raises(PromptNotFoundError):
        loader.load("v99")


def test_load_latest_caches_result() -> None:
    """A second load_latest() call does not hit the repository again."""
    repository = MagicMock(spec=PromptRepository)
    repository.get_latest.return_value = _make_config("v2")
    loader = PromptLoader(repository)

    first = loader.load_latest()
    second = loader.load_latest()

    assert first is second
    repository.get_latest.assert_called_once()


def test_load_latest_populates_version_cache() -> None:
    """load_latest() also warms the per-version cache for that config."""
    repository = MagicMock(spec=PromptRepository)
    repository.get_latest.return_value = _make_config("v2")
    loader = PromptLoader(repository)

    loader.load_latest()
    loader.load("v2")

    repository.get.assert_not_called()


def test_load_latest_propagates_not_found_error() -> None:
    """PromptNotFoundError from get_latest() is not swallowed."""
    repository = MagicMock(spec=PromptRepository)
    repository.get_latest.side_effect = PromptNotFoundError("no prompts available")
    loader = PromptLoader(repository)

    with pytest.raises(PromptNotFoundError):
        loader.load_latest()


def test_list_versions_delegates_to_repository() -> None:
    """list_versions() delegates directly to the repository, uncached."""
    repository = MagicMock(spec=PromptRepository)
    repository.list_versions.return_value = ["v1", "v2"]
    loader = PromptLoader(repository)

    assert loader.list_versions() == ["v1", "v2"]
    assert loader.list_versions() == ["v1", "v2"]
    assert repository.list_versions.call_count == 2


def test_list_versions_propagates_not_found_error() -> None:
    """PromptNotFoundError from list_versions() is not swallowed."""
    repository = MagicMock(spec=PromptRepository)
    repository.list_versions.side_effect = PromptNotFoundError("no prompts available")
    loader = PromptLoader(repository)

    with pytest.raises(PromptNotFoundError):
        loader.list_versions()


def test_load_logs_on_cache_miss(caplog: pytest.LogCaptureFixture) -> None:
    """A cache-miss load() emits an INFO log mentioning the version."""
    repository = MagicMock(spec=PromptRepository)
    repository.get.return_value = _make_config("v1")
    loader = PromptLoader(repository)

    with caplog.at_level(logging.INFO, logger="veris.prompts.loader"):
        loader.load("v1")

    assert any("v1" in record.message for record in caplog.records)


def test_loader_with_real_yaml_repository_selects_latest(
    tmp_path: Path, valid_prompt_data: dict[str, Any]
) -> None:
    """End-to-end: PromptLoader over YamlPromptRepository resolves the latest version."""
    v2_data = dict(valid_prompt_data)
    v2_data["version"] = "v2"
    v2_data["created_at"] = "2026-06-01T00:00:00Z"
    write_prompt_yaml(tmp_path, "v1.yaml", valid_prompt_data)
    write_prompt_yaml(tmp_path, "v2.yaml", v2_data)
    loader = PromptLoader(YamlPromptRepository(tmp_path))

    latest = loader.load_latest()
    versions = loader.list_versions()

    assert latest.version == "v2"
    assert versions == ["v1", "v2"]
