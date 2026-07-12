"""Smoke tests that validate the real, checked-in prompts/ directory."""

from __future__ import annotations

from pathlib import Path

from veris.prompts import create_default_prompt_loader

_REPO_ROOT = Path(__file__).resolve().parents[2]
_PROMPTS_DIR = _REPO_ROOT / "prompts"


def test_real_prompts_directory_loads_without_error() -> None:
    """The checked-in prompts/ directory contains valid, unique versions."""
    loader = create_default_prompt_loader(_PROMPTS_DIR)

    versions = loader.list_versions()

    assert versions == sorted(versions, key=lambda v: int(v.removeprefix("v")))
    assert len(versions) >= 1


def test_real_prompts_directory_latest_matches_highest_created_at() -> None:
    """load_latest() on real data returns the config with the max created_at."""
    loader = create_default_prompt_loader(_PROMPTS_DIR)

    all_configs = [loader.load(version) for version in loader.list_versions()]
    latest = loader.load_latest()

    assert latest.created_at == max(config.created_at for config in all_configs)
