"""Tests for `veris evaluate`."""

from __future__ import annotations

import argparse
from pathlib import Path

import pytest

from tests.llm.conftest import write_prompt
from tests.pipeline.conftest import TASK_NAME
from veris.cli import evaluate
from veris.storage import create_default_run_store


@pytest.fixture(autouse=True)
def _isolated_cwd(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Run each test from an isolated tmp_path with a v1 prompt seeded."""
    prompts_dir = tmp_path / "prompts"
    prompts_dir.mkdir()
    write_prompt(prompts_dir, "v1.yaml")
    monkeypatch.chdir(tmp_path)


def _make_args(**overrides: object) -> argparse.Namespace:
    data: dict[str, object] = {
        "task_name": TASK_NAME,
        "model": "test-model",
        "provider": "mock",
        "metrics": "accuracy,latency",
        "prompt_version": "v1",
        "dataset_version": None,
        "database_url": None,
    }
    data.update(overrides)
    return argparse.Namespace(**data)


def test_run_prints_the_run_summary_and_metrics(capsys: pytest.CaptureFixture[str]) -> None:
    """run() prints the run id, success ratio, and every metric value."""
    exit_code = evaluate.run(_make_args())
    output = capsys.readouterr().out
    assert exit_code == 0
    assert "succeeded" in output
    assert "accuracy" in output
    assert "latency" in output


def test_run_persists_when_database_url_is_given(tmp_path: Path) -> None:
    """Passing --database-url persists the run via a RunStore."""
    database_url = f"sqlite:///{tmp_path / 'evaluate.db'}"
    evaluate.run(_make_args(database_url=database_url))

    store = create_default_run_store(database_url)
    assert len(store.list_runs()) == 1


def test_run_does_not_persist_without_a_database_url(tmp_path: Path) -> None:
    """Without --database-url, nothing is persisted (no side-effect database file)."""
    evaluate.run(_make_args())
    assert not (tmp_path / "veris.db").exists()


def test_register_requires_task_name_model_and_metrics() -> None:
    """--task-name, --model, and --metrics are required."""
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="command")
    evaluate.register(subparsers)

    with pytest.raises(SystemExit):
        parser.parse_args(["evaluate"])
