"""Task handler for the email classification task.

This is the only module in `veris.evaluation` that knows email
classification exists — it bridges the golden email dataset (Phase 4) and
classification prompts (Phase 2/3) to the generic evaluation engine.
"""

from __future__ import annotations

import logging
from typing import Any

from veris.evaluation.task_handler import TaskHandler
from veris.evaluation.task_registry import register_task_handler
from veris.golden_dataset import create_default_dataset_loader
from veris.golden_dataset.exceptions import DatasetNotFoundError
from veris.llm.base import CompletionRequest
from veris.llm.classifier import build_classification_user_prompt
from veris.llm.models import ClassificationSchema
from veris.prompts.models import PromptConfig

_LOGGER = logging.getLogger(__name__)


class EmailClassificationTaskHandler(TaskHandler):
    """Bridges the golden email dataset and classification prompts to the evaluation engine."""

    def load_dataset(self, dataset_version: str | None) -> list[dict[str, Any]]:
        """Load golden dataset email records, optionally filtered to one version.

        Args:
            dataset_version: A specific dataset version to load, e.g. 'v1',
                or None to load every available record.

        Returns:
            Email records as JSON-safe dicts.

        Raises:
            DatasetNotFoundError: If no matching records are available.
        """
        loader = create_default_dataset_loader()
        records = loader.load_all()
        if dataset_version is not None:
            records = [record for record in records if record.dataset_version == dataset_version]
        if not records:
            _LOGGER.error("No golden dataset records found for version=%s", dataset_version)
            raise DatasetNotFoundError(f"No dataset records found for version {dataset_version!r}")
        _LOGGER.info(
            "Loaded %d email classification records (version=%s)", len(records), dataset_version
        )
        return [record.model_dump(mode="json") for record in records]

    def record_id(self, record: dict[str, Any]) -> str:
        """Return the record's `id` field.

        Args:
            record: A record as returned by `load_dataset`.

        Returns:
            The record's unique id.
        """
        return str(record["id"])

    def expected_output(self, record: dict[str, Any]) -> dict[str, Any]:
        """Extract the ground-truth category and summary.

        Args:
            record: A record as returned by `load_dataset`.

        Returns:
            A dict with `category` and `summary` keys.
        """
        return {"category": record["expected_category"], "summary": record["expected_summary"]}

    def build_request(
        self, record: dict[str, Any], prompt: PromptConfig, model: str
    ) -> CompletionRequest:
        """Build a classification completion request for one email record.

        Args:
            record: A record as returned by `load_dataset`.
            prompt: The prompt configuration providing few-shot examples,
                temperature, and max_tokens.
            model: The model identifier to request.

        Returns:
            A `CompletionRequest` targeting `ClassificationSchema`.
        """
        user_prompt = build_classification_user_prompt(prompt, record["email"])
        return CompletionRequest(
            system_prompt=prompt.system_prompt,
            user_prompt=user_prompt,
            model=model,
            temperature=prompt.temperature,
            max_tokens=prompt.max_tokens,
            response_schema=ClassificationSchema,
        )


register_task_handler("email_classification", EmailClassificationTaskHandler())
