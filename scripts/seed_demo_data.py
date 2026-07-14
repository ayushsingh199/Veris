"""Seed Demo Mode's data: a populated SQLite database and HTML reports.

Run from the repository root:

    uv run python scripts/seed_demo_data.py

Every evaluation uses the built-in, deterministic mock LLM provider
(`veris.llm.providers.mock.MockProvider`) against the real, committed
`prompts/` and `golden_dataset/` — no OpenAI/Anthropic API key or network
access is ever used. Running the real `EvaluationPipeline` (unchanged from
Phase 10) four times, twice against each prompt version, produces genuine
(not fabricated) regression comparisons: whatever the mock provider's
deterministic, prompt-seeded output actually differs on between prompt v1
and v2 is what gets flagged, exactly as it would for a real model change.

Produces:
    demo/veris.db        — SQLite database Veris Studio's demo mode reads from
    demo/reports/*.html   — one standalone HTML report per run
"""

from __future__ import annotations

import asyncio
import logging
import shutil
from pathlib import Path

from veris.evaluation.models import EvaluationTask
from veris.notifications.channels.mock import MockChannel
from veris.notifications.dispatcher import NotificationDispatcher
from veris.pipeline import (
    EvaluationPipeline,
    NotificationStep,
    PersistenceStep,
    Pipeline,
    PipelineConfig,
    PipelineContext,
    RegressionStep,
    ReportingStep,
)
from veris.pipeline.steps import EvaluationStep, LoadDatasetStep, LoadPromptStep
from veris.storage import create_default_run_store

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
_LOGGER = logging.getLogger("seed_demo_data")

_REPO_ROOT = Path(__file__).resolve().parent.parent
_DEMO_DIR = _REPO_ROOT / "demo"
_DEMO_DB_PATH = _DEMO_DIR / "veris.db"
_DEMO_REPORTS_DIR = _DEMO_DIR / "reports"

_TASK_NAME = "email_classification"
_METRICS = ["accuracy", "latency", "cost", "token_usage"]

# (prompt_version, branch, commit_sha): three runs on prompt v1 build up
# healthy history, then one run on v2 is compared against that history —
# a real prompt-version regression, not a scripted one.
_RUNS = [
    ("v1", "main", "a1a1a1a"),
    ("v1", "main", "b2b2b2b"),
    ("v1", "main", "c3c3c3c"),
    ("v2", "feature/prompt-v2", "d4d4d4d"),
]


def _build_pipeline(database_url: str) -> EvaluationPipeline:
    """Wire the same seven steps `create_default_evaluation_pipeline` uses.

    A custom `ReportingStep(output_dir=...)` is the only difference — the
    factory hardcodes `"reports"`, and demo data must not be written into
    the repository's own `reports/` output directory.

    Args:
        database_url: The SQLAlchemy URL demo runs/comparisons are persisted to.

    Returns:
        A ready-to-run `EvaluationPipeline`.
    """
    run_store = create_default_run_store(database_url)
    dispatcher = NotificationDispatcher([MockChannel()])
    steps = [
        LoadPromptStep(),
        LoadDatasetStep(),
        EvaluationStep(),
        RegressionStep(),
        PersistenceStep(run_store=run_store, comparison_repository=run_store),
        ReportingStep(output_dir=_DEMO_REPORTS_DIR),
        NotificationStep(dispatcher=dispatcher),
    ]
    return EvaluationPipeline(Pipeline(steps), PipelineConfig().to_merge_policy())


async def _seed() -> None:
    """Run the evaluation pipeline once per demo run, seeding the demo database and reports."""
    if _DEMO_DIR.exists():
        _LOGGER.info("Removing existing demo directory: %s", _DEMO_DIR)
        shutil.rmtree(_DEMO_DIR)
    _DEMO_REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    database_url = f"sqlite:///{_DEMO_DB_PATH}"
    pipeline = _build_pipeline(database_url)

    for index, (prompt_version, branch, commit_sha) in enumerate(_RUNS, start=1):
        task = EvaluationTask(
            task_name=_TASK_NAME,
            description=f"Demo seed run {index} ({prompt_version})",
            prompt_version=prompt_version,
            provider="mock",
            model="gpt-4o-mini",
            metrics=_METRICS,
        )
        context = PipelineContext(task=task, branch=branch, commit_sha=commit_sha)
        _LOGGER.info(
            "Seeding run %d/%d: prompt=%s branch=%s", index, len(_RUNS), prompt_version, branch
        )
        result = await pipeline.run(context)
        _LOGGER.info("Run %d complete: status=%s", index, result.status.value)

    _LOGGER.info("Demo data ready: %s, %s", _DEMO_DB_PATH, _DEMO_REPORTS_DIR)


def main() -> int:
    """Seed demo mode's database and reports.

    Returns:
        0 on success, 1 if seeding failed.
    """
    try:
        asyncio.run(_seed())
    except Exception:
        _LOGGER.exception("Failed to seed demo data")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
