"""Tests for `PromptService`."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from veris.api.services.prompt_service import PromptService
from veris.prompts.exceptions import PromptNotFoundError
from veris.prompts.loader import PromptLoader
from veris.prompts.models import FewShotExample, PromptConfig
from veris.prompts.repository import PromptRepository


class _FakePromptRepository(PromptRepository):
    """An in-memory `PromptRepository` double."""

    def __init__(self, configs: dict[str, PromptConfig]) -> None:
        self._configs = configs

    def get(self, version: str) -> PromptConfig:
        try:
            return self._configs[version]
        except KeyError as exc:
            raise PromptNotFoundError(f"no such prompt version {version!r}") from exc

    def get_latest(self) -> PromptConfig:
        return max(self._configs.values(), key=lambda config: config.created_at)

    def list_versions(self) -> list[str]:
        return list(self._configs)


def _make_prompt(version: str, *, created_at: datetime) -> PromptConfig:
    return PromptConfig(
        version=version,
        created_at=created_at,
        description=f"revision {version}",
        model_name="gpt-4o-mini",
        temperature=0.2,
        max_tokens=256,
        system_prompt="You are a helpful assistant.",
        few_shot_examples=[FewShotExample(input="hi", output="hello")],
    )


@pytest.fixture
def prompt_service() -> PromptService:
    """A `PromptService` backed by two fake prompt versions."""
    configs = {
        "v1": _make_prompt("v1", created_at=datetime(2026, 1, 1, tzinfo=UTC)),
        "v2": _make_prompt("v2", created_at=datetime(2026, 2, 1, tzinfo=UTC)),
    }
    return PromptService(PromptLoader(_FakePromptRepository(configs)))


def test_list_prompts_returns_newest_first(prompt_service: PromptService) -> None:
    """list_prompts() orders by created_at descending."""
    versions = [config.version for config in prompt_service.list_prompts()]
    assert versions == ["v2", "v1"]


def test_get_prompt_returns_the_matching_version(prompt_service: PromptService) -> None:
    """get_prompt() retrieves the exact requested version."""
    config = prompt_service.get_prompt("v1")
    assert config.version == "v1"
    assert config.few_shot_examples[0].output == "hello"


def test_get_prompt_raises_for_an_unknown_version(prompt_service: PromptService) -> None:
    """get_prompt() propagates PromptNotFoundError for an unknown version."""
    with pytest.raises(PromptNotFoundError):
        prompt_service.get_prompt("v99")
