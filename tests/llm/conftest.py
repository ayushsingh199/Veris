"""Shared fixtures and helpers for LLM module tests."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import httpx
import openai

from tests.prompts.conftest import write_prompt_yaml


def prompt_yaml_data(**overrides: Any) -> dict[str, Any]:
    """Return a valid prompt YAML mapping, with optional field overrides.

    Args:
        **overrides: Field values to override in the base mapping.

    Returns:
        A mapping suitable for writing as a prompt YAML file.
    """
    data: dict[str, Any] = {
        "version": "v1",
        "created_at": "2026-01-01T00:00:00Z",
        "description": "Test prompt.",
        "model_name": "gpt-4o-mini",
        "temperature": 0.2,
        "max_tokens": 64,
        "system_prompt": "You are a support ticket classifier.",
        "few_shot_examples": [{"input": "I was double charged", "output": "billing"}],
    }
    data.update(overrides)
    return data


def write_prompt(tmp_path: Path, filename: str, **overrides: Any) -> Path:
    """Write a valid prompt YAML file under `tmp_path`.

    Args:
        tmp_path: Destination directory.
        filename: File name, e.g. 'v1.yaml'.
        **overrides: Field values to override in the base mapping.

    Returns:
        The path to the written file.
    """
    return write_prompt_yaml(tmp_path, filename, prompt_yaml_data(**overrides))


def make_timeout_error() -> openai.APITimeoutError:
    """Build a real `openai.APITimeoutError` without any network access."""
    request = httpx.Request("POST", "https://api.openai.com/v1/chat/completions")
    return openai.APITimeoutError(request=request)


def make_connection_error() -> openai.APIConnectionError:
    """Build a real `openai.APIConnectionError` without any network access."""
    request = httpx.Request("POST", "https://api.openai.com/v1/chat/completions")
    return openai.APIConnectionError(request=request)


def make_rate_limit_error() -> openai.RateLimitError:
    """Build a real `openai.RateLimitError` without any network access."""
    request = httpx.Request("POST", "https://api.openai.com/v1/chat/completions")
    response = httpx.Response(429, request=request)
    return openai.RateLimitError("rate limited", response=response, body=None)


def make_internal_server_error() -> openai.InternalServerError:
    """Build a real `openai.InternalServerError` without any network access."""
    request = httpx.Request("POST", "https://api.openai.com/v1/chat/completions")
    response = httpx.Response(500, request=request)
    return openai.InternalServerError("server error", response=response, body=None)


def make_bad_request_error() -> openai.BadRequestError:
    """Build a real `openai.BadRequestError` without any network access."""
    request = httpx.Request("POST", "https://api.openai.com/v1/chat/completions")
    response = httpx.Response(400, request=request)
    return openai.BadRequestError("bad request", response=response, body=None)
