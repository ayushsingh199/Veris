"""A handful of true end-to-end tests: real engines, real (SQLite) persistence, zero mocks.

Every other test in `tests/api/` injects fakes via `app.dependency_overrides`
for speed and isolation. These few tests instead `chdir` into an isolated
`tmp_path` seeded with a real prompt/dataset (the same discipline
`tests/pipeline/` established) and drive the actual FastAPI app end to
end, proving the whole stack — routers, services, DI, background tasks,
and the real Veris engines — genuinely works together.
"""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from tests.golden_dataset.conftest import write_dataset
from tests.llm.conftest import write_prompt
from tests.pipeline.conftest import TASK_NAME
from veris.api.app import create_app
from veris.api.config import APISettings

_GOLDEN_RECORD = {
    "id": "email-001",
    "email": "My card was charged twice this month, can you help?",
    "expected_category": "billing",
    "expected_summary": "Customer reports being double-charged.",
    "difficulty": "easy",
    "notes": "",
    "tags": [],
    "created_at": datetime(2026, 1, 1, tzinfo=UTC).isoformat(),
    "dataset_version": "v1",
}


@pytest.fixture
def real_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    """A TestClient over a real app, isolated in a scratch working directory.

    Seeds both `prompts/v1.yaml` (read by `LoadPromptStep`/`EvaluationRunner`)
    and `golden_dataset/v1.json` (read by `LoadDatasetStep`, which always
    consults the real golden dataset system regardless of the task's own
    handler — see `veris.pipeline.steps.load_dataset`).
    """
    prompts_dir = tmp_path / "prompts"
    prompts_dir.mkdir()
    write_prompt(prompts_dir, "v1.yaml")

    dataset_dir = tmp_path / "golden_dataset"
    dataset_dir.mkdir()
    write_dataset(dataset_dir, "v1.json", [_GOLDEN_RECORD])

    monkeypatch.chdir(tmp_path)

    settings = APISettings(database_url=f"sqlite:///{tmp_path / 'veris.db'}")
    return TestClient(create_app(settings))


def test_full_evaluation_lifecycle(real_client: TestClient) -> None:
    """POST /evaluations really runs, persists, and becomes visible via GET /runs and /reports."""
    payload = {
        "task_name": TASK_NAME,
        "model": "test-model",
        "provider": "mock",
        "metrics": ["accuracy", "latency"],
    }

    create_response = real_client.post("/api/v1/evaluations", json=payload)
    assert create_response.status_code == 201
    run_id = create_response.json()["run_id"]

    get_response = real_client.get(f"/api/v1/evaluations/{run_id}")
    assert get_response.status_code == 200
    assert get_response.json()["run_id"] == run_id

    run_response = real_client.get(f"/api/v1/runs/{run_id}")
    assert run_response.status_code == 200
    assert run_response.json()["task_name"] == TASK_NAME

    report_response = real_client.get(f"/api/v1/reports/{run_id}")
    assert report_response.status_code == 200

    download_response = real_client.get(f"/api/v1/reports/{run_id}/download")
    assert download_response.status_code == 200
    assert "<html" in download_response.text.lower()

    list_response = real_client.get("/api/v1/runs", params={"task_name": TASK_NAME})
    assert list_response.status_code == 200
    assert list_response.json()["total"] >= 1

    delete_response = real_client.delete(f"/api/v1/runs/{run_id}")
    assert delete_response.status_code == 200
    assert real_client.get(f"/api/v1/runs/{run_id}").status_code == 404


def test_pipeline_run_persists_a_new_run(real_client: TestClient) -> None:
    """POST /pipeline/run really executes (as a background task) and produces a persisted run."""
    payload = {
        "task_name": TASK_NAME,
        "model": "test-model",
        "provider": "mock",
        "metrics": ["accuracy"],
        "branch": "feature/x",
        "commit_sha": "abc123",
    }

    response = real_client.post("/api/v1/pipeline/run", json=payload)
    assert response.status_code == 202

    runs = real_client.get("/api/v1/runs", params={"task_name": TASK_NAME}).json()
    assert runs["total"] >= 1


def test_notification_test_endpoint_dispatches_via_console_channel(real_client: TestClient) -> None:
    """POST /notifications/test really builds and queues a message for the default ConsoleChannel.

    Doesn't assert on captured stdout: the background task's `print()`
    races with the test process's own output capture in a way that isn't
    reliably observable here. `ConsoleChannel` printing correctly is
    already covered by its own unit tests; this test only proves the API
    successfully reaches a real, configured dispatcher end to end.
    """
    response = real_client.post(
        "/api/v1/notifications/test", json={"title": "E2E Test", "severity": "WARNING"}
    )
    assert response.status_code == 202
    body = response.json()
    assert body["queued"] is True
    assert body["dedup_key"] == "api_test:E2E Test"
