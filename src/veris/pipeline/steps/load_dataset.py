"""`LoadDatasetStep`: confirms the golden dataset is available before evaluating.

Same rationale as `LoadPromptStep`: `EvaluationRunner` reloads the dataset
itself via the task's `TaskHandler`, so this step doesn't replace that
loading mechanism — it fails fast, under its own name, before the more
expensive `EvaluationStep` starts.
"""

from __future__ import annotations

import logging

from veris.golden_dataset import create_default_dataset_loader
from veris.golden_dataset.loader import GoldenDatasetLoader
from veris.pipeline.models import PipelineContext
from veris.pipeline.step import PipelineStep

_LOGGER = logging.getLogger(__name__)


class LoadDatasetStep(PipelineStep):
    """Confirms the golden dataset loads successfully and records its size."""

    name = "load_dataset"
    required = True

    def __init__(self, dataset_loader: GoldenDatasetLoader | None = None) -> None:
        """Initialize the step.

        Args:
            dataset_loader: Loads golden dataset records. Defaults to the
                default JSON-backed `GoldenDatasetLoader`.
        """
        self._dataset_loader = dataset_loader or create_default_dataset_loader()

    async def run(self, context: PipelineContext) -> PipelineContext:
        """Load every golden dataset record and record the count.

        Args:
            context: The pipeline state so far.

        Returns:
            `context` with `dataset_record_count` set.

        Raises:
            DatasetNotFoundError: If no dataset files are available.
            DuplicateRecordError: If two records share the same id.
        """
        records = self._dataset_loader.load_all()
        context.dataset_record_count = len(records)
        _LOGGER.info("Dataset resolved: records=%d", len(records))
        return context
