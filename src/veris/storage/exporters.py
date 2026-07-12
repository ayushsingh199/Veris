"""Exporters that turn an `EvaluationResult` into a portable JSON or CSV string.

Deliberately backend-agnostic: both functions take an already-loaded
`EvaluationResult` (from any `RunStore`, or even `FileSystemArtifactRepository`)
rather than a `run_id` + store — a future HTML reporting layer can reuse
the exact same data these functions already consume.
"""

from __future__ import annotations

import csv
import io
import json
import logging

from veris.evaluation.results import EvaluationResult

_LOGGER = logging.getLogger(__name__)

_CSV_FIELDNAMES = [
    "record_id",
    "success",
    "error",
    "latency_ms",
    "input_tokens",
    "output_tokens",
    "total_tokens",
    "estimated_cost",
    "timestamp",
    "expected_output",
    "actual_output",
]


def export_run_to_json(result: EvaluationResult) -> str:
    """Serialize a run's full result to a pretty-printed JSON string.

    Args:
        result: The evaluation result to export.

    Returns:
        A pretty-printed JSON document containing the task, every
        prediction, and the summary.
    """
    document = result.model_dump_json(indent=2)
    _LOGGER.info(
        "Exported run to JSON: run_id=%s predictions=%d", result.run_id, len(result.predictions)
    )
    return document


def export_run_to_csv(result: EvaluationResult) -> str:
    """Serialize a run's predictions to a CSV string, one row per prediction.

    Args:
        result: The evaluation result to export.

    Returns:
        A CSV document with a header row and one data row per prediction.
        `expected_output` and `actual_output` are embedded as JSON strings,
        since predictions are free-form dicts that vary by task.
    """
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=_CSV_FIELDNAMES)
    writer.writeheader()
    for prediction in result.predictions:
        writer.writerow(
            {
                "record_id": prediction.record_id,
                "success": prediction.error is None,
                "error": prediction.error or "",
                "latency_ms": prediction.latency_ms,
                "input_tokens": prediction.input_tokens,
                "output_tokens": prediction.output_tokens,
                "total_tokens": prediction.total_tokens,
                "estimated_cost": prediction.estimated_cost,
                "timestamp": prediction.timestamp.isoformat(),
                "expected_output": json.dumps(prediction.expected_output),
                "actual_output": json.dumps(prediction.actual_output),
            }
        )
    _LOGGER.info(
        "Exported run to CSV: run_id=%s predictions=%d", result.run_id, len(result.predictions)
    )
    return buffer.getvalue()
