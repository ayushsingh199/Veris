"""Tests for the /notifications resource endpoint, using a mocked `NotificationService`."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient

from veris.api.dependencies.services import get_notification_service
from veris.api.services.notification_service import NotificationService
from veris.notifications.models import NotificationMessage, NotificationResult


class _FakeNotificationService(NotificationService):
    """A `NotificationService` double that never touches a real dispatcher."""

    def __init__(self, *, configured: bool = True) -> None:
        self._configured = configured
        self.dispatched: list[NotificationMessage] = []

    @property
    def is_configured(self) -> bool:
        return self._configured

    async def dispatch(self, message: NotificationMessage) -> list[NotificationResult]:
        self.dispatched.append(message)
        return []


def _override(app: FastAPI, service: NotificationService) -> None:
    app.dependency_overrides[get_notification_service] = lambda: service


def test_test_notification_queues_and_returns_202(app: FastAPI, client: TestClient) -> None:
    """POST /notifications/test builds and queues a message, returning 202."""
    service = _FakeNotificationService()
    _override(app, service)

    response = client.post(
        "/api/v1/notifications/test",
        json={"title": "Hello", "body": "World", "severity": "WARNING"},
    )

    assert response.status_code == 202
    body = response.json()
    assert body["queued"] is True
    assert body["severity"] == "WARNING"
    assert len(service.dispatched) == 1
    assert service.dispatched[0].title == "Hello"


def test_test_notification_uses_default_values(app: FastAPI, client: TestClient) -> None:
    """POST /notifications/test with an empty body uses the schema's defaults."""
    service = _FakeNotificationService()
    _override(app, service)

    response = client.post("/api/v1/notifications/test", json={})

    assert response.status_code == 202
    assert response.json()["severity"] == "PASS"


def test_test_notification_rejects_unregistered_severity(app: FastAPI, client: TestClient) -> None:
    """POST /notifications/test 422s for a severity that isn't registered."""
    response = client.post("/api/v1/notifications/test", json={"severity": "NOT_A_SEVERITY"})
    assert response.status_code == 422


def test_test_notification_rejects_blank_title(app: FastAPI, client: TestClient) -> None:
    """POST /notifications/test 422s for a blank title."""
    response = client.post("/api/v1/notifications/test", json={"title": "   "})
    assert response.status_code == 422


def test_test_notification_503_when_not_configured(app: FastAPI, client: TestClient) -> None:
    """POST /notifications/test reports 503 when no channels are configured."""
    _override(app, _FakeNotificationService(configured=False))
    response = client.post("/api/v1/notifications/test", json={})
    assert response.status_code == 503
    assert response.json()["error_code"] == "service_unavailable"
