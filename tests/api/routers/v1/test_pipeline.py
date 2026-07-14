"""Tests for the /pipeline resource endpoint, using a mocked `PipelineService`."""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi import FastAPI
from fastapi.testclient import TestClient

from veris.api.dependencies.services import get_pipeline_service
from veris.api.services.pipeline_service import PipelineService
from veris.pipeline.models import ExitCode, PipelineContext, PipelineResult, PipelineStatus


class _FakePipelineService(PipelineService):
    """A `PipelineService` double that never runs a real evaluation."""

    def __init__(self) -> None:
        self.received_contexts: list[PipelineContext] = []

    async def run(self, context: PipelineContext) -> PipelineResult:
        self.received_contexts.append(context)
        now = datetime.now(UTC)
        return PipelineResult(
            status=PipelineStatus.SUCCESS,
            exit_code=ExitCode.SUCCESS,
            context=context,
            step_results=[],
            started_at=now,
            completed_at=now,
        )


def _override(app: FastAPI, service: PipelineService) -> None:
    app.dependency_overrides[get_pipeline_service] = lambda: service


def test_run_pipeline_returns_202_and_queues_background_run(
    app: FastAPI, client: TestClient
) -> None:
    """POST /pipeline/run acknowledges immediately and runs the pipeline in the background."""
    service = _FakePipelineService()
    _override(app, service)

    payload = {
        "task_name": "email_classification",
        "model": "gpt-4o-mini",
        "provider": "mock",
        "metrics": ["accuracy"],
        "branch": "feature/x",
        "commit_sha": "abc123",
    }
    response = client.post("/api/v1/pipeline/run", json=payload)

    assert response.status_code == 202
    body = response.json()
    assert body["queued"] is True
    assert body["branch"] == "feature/x"
    assert "poll" in body["message"].lower() or "GET" in body["message"]
    assert len(service.received_contexts) == 1
    assert service.received_contexts[0].branch == "feature/x"
    assert service.received_contexts[0].task.task_name == "email_classification"


def test_run_pipeline_rejects_blank_branch(app: FastAPI, client: TestClient) -> None:
    """POST /pipeline/run 422s when branch is blank."""
    payload = {
        "task_name": "t",
        "model": "m",
        "metrics": ["accuracy"],
        "branch": "  ",
        "commit_sha": "abc",
    }
    response = client.post("/api/v1/pipeline/run", json=payload)
    assert response.status_code == 422


def test_run_pipeline_rejects_empty_metrics(app: FastAPI, client: TestClient) -> None:
    """POST /pipeline/run 422s when metrics is empty."""
    payload = {
        "task_name": "t",
        "model": "m",
        "metrics": [],
        "branch": "main",
        "commit_sha": "abc",
    }
    response = client.post("/api/v1/pipeline/run", json=payload)
    assert response.status_code == 422
