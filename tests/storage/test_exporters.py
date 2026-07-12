"""Tests for `export_run_to_json` / `export_run_to_csv`."""

from __future__ import annotations

import csv
import io
import json

from tests.storage.conftest import make_prediction, make_result
from veris.storage.exporters import export_run_to_csv, export_run_to_json


def test_export_run_to_json_round_trips_via_evaluation_result() -> None:
    """The exported JSON deserializes back into an equivalent EvaluationResult."""
    from veris.evaluation.results import EvaluationResult

    result = make_result("run-1")
    document = export_run_to_json(result)

    reloaded = EvaluationResult.model_validate_json(document)
    assert reloaded.run_id == "run-1"
    assert reloaded == result


def test_export_run_to_json_is_pretty_printed() -> None:
    """The exported JSON is indented (not a single compact line)."""
    document = export_run_to_json(make_result("run-1"))
    assert document.count("\n") > 5


def test_export_run_to_csv_has_one_row_per_prediction() -> None:
    """The exported CSV has a header row plus one row per prediction."""
    result = make_result(
        "run-1",
        predictions=[
            make_prediction("rec-1"),
            make_prediction("rec-2", error="timeout", actual_output=None),
        ],
    )
    document = export_run_to_csv(result)

    reader = csv.DictReader(io.StringIO(document))
    rows = list(reader)
    assert len(rows) == 2
    assert rows[0]["record_id"] == "rec-1"
    assert rows[0]["success"] == "True"
    assert rows[1]["record_id"] == "rec-2"
    assert rows[1]["success"] == "False"
    assert rows[1]["error"] == "timeout"


def test_export_run_to_csv_embeds_output_dicts_as_json() -> None:
    """expected_output/actual_output are embedded as parseable JSON strings."""
    result = make_result("run-1", predictions=[make_prediction("rec-1")])
    document = export_run_to_csv(result)

    row = next(csv.DictReader(io.StringIO(document)))
    assert json.loads(row["expected_output"]) == {"label": "a"}
    assert json.loads(row["actual_output"]) == {"label": "a"}


def test_export_run_to_csv_handles_empty_predictions() -> None:
    """An empty prediction list still produces a valid CSV with just a header."""
    result = make_result("run-1", predictions=[])
    document = export_run_to_csv(result)

    rows = list(csv.DictReader(io.StringIO(document)))
    assert rows == []
