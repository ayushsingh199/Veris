"""DI providers for the prompt and golden dataset loaders (Phase 13)."""

from __future__ import annotations

from fastapi import Request

from veris.golden_dataset.loader import GoldenDatasetLoader
from veris.prompts.loader import PromptLoader


def get_prompt_loader(request: Request) -> PromptLoader:
    """Return the app's configured `PromptLoader`.

    Args:
        request: The current request, used only to reach `app.state`.

    Returns:
        The `PromptLoader` built once at app startup.
    """
    prompt_loader: PromptLoader = request.app.state.prompt_loader
    return prompt_loader


def get_dataset_loader(request: Request) -> GoldenDatasetLoader:
    """Return the app's configured `GoldenDatasetLoader`.

    Args:
        request: The current request, used only to reach `app.state`.

    Returns:
        The `GoldenDatasetLoader` built once at app startup.
    """
    dataset_loader: GoldenDatasetLoader = request.app.state.dataset_loader
    return dataset_loader
