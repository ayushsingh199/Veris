"""Prompt version resource endpoints: list, get."""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends

from veris.api.auth import require_authentication
from veris.api.dependencies.services import get_prompt_service
from veris.api.schemas.prompts import FewShotExampleResponse, PromptDetail, PromptSummary
from veris.api.services.prompt_service import PromptService
from veris.prompts.models import PromptConfig

_LOGGER = logging.getLogger(__name__)

router = APIRouter(
    prefix="/prompts", tags=["prompts"], dependencies=[Depends(require_authentication)]
)


def _to_summary(config: PromptConfig) -> PromptSummary:
    """Map a `PromptConfig` domain model to its API list-view schema.

    Args:
        config: The domain model to map.

    Returns:
        The mapped `PromptSummary`.
    """
    return PromptSummary(
        version=config.version,
        description=config.description,
        model_name=config.model_name,
        temperature=config.temperature,
        max_tokens=config.max_tokens,
        created_at=config.created_at,
        few_shot_example_count=len(config.few_shot_examples),
    )


def _to_detail(config: PromptConfig) -> PromptDetail:
    """Map a `PromptConfig` domain model to its API detail-view schema.

    Args:
        config: The domain model to map.

    Returns:
        The mapped `PromptDetail`.
    """
    return PromptDetail(
        **_to_summary(config).model_dump(),
        system_prompt=config.system_prompt,
        few_shot_examples=[
            FewShotExampleResponse(input=example.input, output=example.output)
            for example in config.few_shot_examples
        ],
    )


@router.get("", response_model=list[PromptSummary], summary="List prompt versions")
async def list_prompts(
    service: PromptService = Depends(get_prompt_service),
) -> list[PromptSummary]:
    """List every available prompt version, newest first.

    Args:
        service: Injected `PromptService`.

    Returns:
        Every `PromptSummary`, ordered by creation date descending.
    """
    return [_to_summary(config) for config in service.list_prompts()]


@router.get("/{version}", response_model=PromptDetail, summary="Get a prompt version")
async def get_prompt(
    version: str, service: PromptService = Depends(get_prompt_service)
) -> PromptDetail:
    """Retrieve one prompt version, including its full text and examples.

    Args:
        version: The version identifier to retrieve, e.g. 'v1'.
        service: Injected `PromptService`.

    Returns:
        The `PromptDetail`.
    """
    return _to_detail(service.get_prompt(version))
