"""Abstract task handler interface — the port that makes the evaluation
engine task-agnostic.

A `TaskHandler` is the only place task-specific knowledge lives: how to
load a task's dataset, how to build an LLM request from one record, and
how to extract that record's ground truth. `EvaluationRunner` and every
`Metric` depend only on this interface's output shape (plain dicts),
never on a concrete dataset record type like `EmailRecord`.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from veris.llm.base import CompletionRequest
from veris.prompts.models import PromptConfig


class TaskHandler(ABC):
    """Bridges one evaluation task type to the generic evaluation engine."""

    @abstractmethod
    def load_dataset(self, dataset_version: str | None) -> list[dict[str, Any]]:
        """Load this task's dataset records as plain, JSON-safe dicts.

        Args:
            dataset_version: A specific dataset version to load, or None
                to load all available records.

        Returns:
            Dataset records as dicts; each must include an `'id'` key.

        Raises:
            DatasetNotFoundError: If no matching records are available.
        """

    @abstractmethod
    def record_id(self, record: dict[str, Any]) -> str:
        """Return the unique identifier for one dataset record.

        Args:
            record: A record as returned by `load_dataset`.

        Returns:
            The record's unique id.
        """

    @abstractmethod
    def expected_output(self, record: dict[str, Any]) -> dict[str, Any]:
        """Extract the ground-truth output fields from one dataset record.

        Args:
            record: A record as returned by `load_dataset`.

        Returns:
            A dict of expected output fields, comparable against a
            prediction's `actual_output`.
        """

    @abstractmethod
    def build_request(
        self, record: dict[str, Any], prompt: PromptConfig, model: str
    ) -> CompletionRequest:
        """Build the LLM completion request for one dataset record.

        Args:
            record: A record as returned by `load_dataset`.
            prompt: The prompt configuration to use (system prompt,
                few-shot examples, temperature, max_tokens).
            model: The model identifier to request (from `EvaluationTask.model`).

        Returns:
            A fully-formed `CompletionRequest` ready to send via `LLMClient`.
        """
