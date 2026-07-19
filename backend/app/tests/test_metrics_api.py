"""Tests for the /metrics REST endpoint.

Uses FastAPI's dependency_overrides to inject a fake MetricsService, so
this exercises routing and response shaping without needing a real
database or OpenSearch connection.
"""
import pytest

from app.dependencies.auth import get_current_user
from app.dependencies.services import get_metrics_service
from app.schemas.auth import TokenPayload


class FakeMetricsService:
    def get_metrics(self):
        return {
            "total_logs": 100,
            "total_detections": 5,
            "total_incidents": 3,
            "severity_distribution": [{"severity": "high", "count": 3}],
            "detection_latency": {"average_ms": 120.5, "last_ms": 150.0, "total_detect_runs": 2},
            "average_response_time_seconds": 1800.0,
        }


@pytest.fixture()
def authed_client(app, client):
    app.dependency_overrides[get_current_user] = lambda: TokenPayload(
        sub="test-user", role="viewer", type="access"
    )
    app.dependency_overrides[get_metrics_service] = lambda: FakeMetricsService()
    yield client
    app.dependency_overrides.clear()


def test_get_metrics_returns_full_payload(authed_client):
    response = authed_client.get("/api/v1/metrics")
    assert response.status_code == 200
    body = response.json()
    assert body["total_logs"] == 100
    assert body["total_detections"] == 5
    assert body["total_incidents"] == 3
    assert body["detection_latency"]["average_ms"] == 120.5
    assert body["average_response_time_seconds"] == 1800.0


def test_get_metrics_accessible_to_any_authenticated_role(app, client):
    app.dependency_overrides[get_current_user] = lambda: TokenPayload(
        sub="test-viewer", role="viewer", type="access"
    )
    app.dependency_overrides[get_metrics_service] = lambda: FakeMetricsService()
    response = client.get("/api/v1/metrics")
    app.dependency_overrides.clear()
    assert response.status_code == 200


def test_get_metrics_requires_authentication(app, client):
    app.dependency_overrides[get_metrics_service] = lambda: FakeMetricsService()
    response = client.get("/api/v1/metrics")
    app.dependency_overrides.clear()
    assert response.status_code == 401