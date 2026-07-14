"""Tests for the /prompts resource endpoints, using a mocked `PromptService`."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from veris.api.dependencies.services import get_prompt_service
from veris.api.services.prompt_service import PromptService
from veris.prompts.exceptions import PromptNotFoundError
from veris.prompts.models import FewShotExample, PromptConfig


class _FakePromptService(PromptService):
    """A `PromptService` double that never touches a real `PromptLoader`."""

    def __init__(self, configs: dict[str, PromptConfig]) -> None:
        super().__init__(prompt_loader=None)  # type: ignore[arg-type]
        self._configs = configs

    def list_prompts(self) -> list[PromptConfig]:
        return sorted(self._configs.values(), key=lambda config: config.created_at, reverse=True)

    def get_prompt(self, version: str) -> PromptConfig:
        try:
            return self._configs[version]
        except KeyError as exc:
            raise PromptNotFoundError(f"no such prompt version {version!r}") from exc


@pytest.fixture
def fake_prompt_service() -> _FakePromptService:
    """A fake service seeded with two prompt versions."""
    return _FakePromptService(
        {
            "v1": PromptConfig(
                version="v1",
                created_at=datetime(2026, 1, 1, tzinfo=UTC),
                description="first revision",
                model_name="gpt-4o-mini",
                temperature=0.2,
                max_tokens=256,
                system_prompt="You are a helpful assistant.",
                few_shot_examples=[FewShotExample(input="hi", output="hello")],
            ),
            "v2": PromptConfig(
                version="v2",
                created_at=datetime(2026, 2, 1, tzinfo=UTC),
                description="second revision",
                model_name="gpt-4o-mini",
                temperature=0.3,
                max_tokens=512,
                system_prompt="You are an even more helpful assistant.",
                few_shot_examples=[],
            ),
        }
    )


def _override(app: FastAPI, service: PromptService) -> None:
    app.dependency_overrides[get_prompt_service] = lambda: service


def test_list_prompts_returns_newest_first(
    app: FastAPI, client: TestClient, fake_prompt_service: _FakePromptService
) -> None:
    """GET /prompts lists every version, newest first."""
    _override(app, fake_prompt_service)
    response = client.get("/api/v1/prompts")
    assert response.status_code == 200
    body = response.json()
    assert [item["version"] for item in body] == ["v2", "v1"]
    assert body[1]["few_shot_example_count"] == 1


def test_get_prompt_returns_full_detail(
    app: FastAPI, client: TestClient, fake_prompt_service: _FakePromptService
) -> None:
    """GET /prompts/{version} includes the system prompt and few-shot examples."""
    _override(app, fake_prompt_service)
    response = client.get("/api/v1/prompts/v1")
    assert response.status_code == 200
    body = response.json()
    assert body["system_prompt"] == "You are a helpful assistant."
    assert body["few_shot_examples"] == [{"input": "hi", "output": "hello"}]


def test_get_prompt_returns_404_for_an_unknown_version(
    app: FastAPI, client: TestClient, fake_prompt_service: _FakePromptService
) -> None:
    """GET /prompts/{version} returns 404 for a version that doesn't exist."""
    _override(app, fake_prompt_service)
    response = client.get("/api/v1/prompts/v99")
    assert response.status_code == 404
