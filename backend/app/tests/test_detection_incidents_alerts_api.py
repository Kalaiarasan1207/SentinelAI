"""Tests for /detect, /incidents, and /alerts REST endpoints.

Uses FastAPI's dependency_overrides to inject fake services/repositories,
so these tests exercise routing, role gating, and response shaping
without needing a real database, OpenSearch, or trained ML model.
"""
import uuid
from datetime import datetime, timezone

import pytest

from app.dependencies.auth import get_current_user
from app.dependencies.services import (
    get_detection_service,
    get_incident_generation_service,
    get_incident_repository,
    get_log_search_service,
)
from app.detection.detector_base import DetectionResult, DetectionSource, Severity
from app.schemas.auth import TokenPayload


class _FakeIncident:
    def __init__(self, **kwargs):
        self.id = kwargs.pop("id", uuid.uuid4())
        self.created_at = kwargs.pop("created_at", datetime.now(timezone.utc))
        self.updated_at = kwargs.pop("updated_at", datetime.now(timezone.utc))
        for key, value in kwargs.items():
            setattr(self, key, value)


def _make_fake_incident(**overrides):
    defaults = dict(
        title="Test Incident",
        severity="high",
        status="detected",
        detection_source="sigma_rule_detector",
        detected_at=datetime.now(timezone.utc),
        detection_id="det-001",
        threat_type="credential_access",
        risk_score=75,
        evidence={"matched_fields": {}},
        timeline=[{"event": "detected"}],
    )
    defaults.update(overrides)
    return _FakeIncident(**defaults)


class FakeIncidentRepository:
    def __init__(self):
        self._incidents = {}

    def seed(self, incident):
        self._incidents[incident.id] = incident

    def get_by_id(self, incident_id):
        return self._incidents.get(incident_id)

    def list_recent(self, skip=0, limit=100):
        items = sorted(self._incidents.values(), key=lambda i: i.created_at, reverse=True)
        return items[skip: skip + limit]

    def list_by_status(self, status, skip=0, limit=100):
        items = [i for i in self._incidents.values() if i.status == status]
        return items[skip: skip + limit]

    def list_active(self, skip=0, limit=100):
        items = [i for i in self._incidents.values() if i.status not in ("resolved", "closed")]
        return items[skip: skip + limit]

    def count_all(self):
        return len(self._incidents)

    def count_by_status(self, status):
        return sum(1 for i in self._incidents.values() if i.status == status)

    def count_active(self):
        return sum(1 for i in self._incidents.values() if i.status not in ("resolved", "closed"))

    def update_status(self, incident, status):
        incident.status = status
        incident.timeline = list(incident.timeline or []) + [{"event": "status_changed"}]
        return incident

    def get_statistics(self):
        return {
            "total_incidents": len(self._incidents),
            "by_severity": [{"severity": "high", "count": len(self._incidents)}],
            "by_status": [{"status": "detected", "count": len(self._incidents)}],
            "by_threat_type": [{"threat_type": "credential_access", "count": len(self._incidents)}],
        }


class FakeLogSearchService:
    def search_logs(self, **kwargs):
        return 1, [{"log_id": "log-1", "username": "alice", "hostname": "dc-01", "action": "failed_login"}]


class FakeDetectionService:
    def run_detection_on_logs(self, log_entries):
        return [
            DetectionResult(
                source=DetectionSource.SIGMA_RULE,
                rule_id="rule-1",
                log_id="log-1",
                severity=Severity.HIGH,
                confidence=0.9,
                description="Test detection",
            )
        ]


class FakeIncidentGenerationService:
    def generate_incidents(self, detections, log_entries_by_id):
        return [_make_fake_incident(detection_id=d.detection_id) for d in detections]


@pytest.fixture()
def incident_repo():
    return FakeIncidentRepository()


@pytest.fixture()
def authed_client(app, client, incident_repo):
    app.dependency_overrides[get_current_user] = lambda: TokenPayload(
        sub="test-analyst", role="analyst", type="access"
    )
    app.dependency_overrides[get_incident_repository] = lambda: incident_repo
    app.dependency_overrides[get_log_search_service] = lambda: FakeLogSearchService()
    app.dependency_overrides[get_detection_service] = lambda: FakeDetectionService()
    app.dependency_overrides[get_incident_generation_service] = lambda: FakeIncidentGenerationService()
    yield client
    app.dependency_overrides.clear()


# --- /detect -------------------------------------------------------------


def test_detect_returns_summary_and_incidents(authed_client):
    response = authed_client.post("/api/v1/detect", json={"limit": 100})
    assert response.status_code == 200
    body = response.json()
    assert body["logs_scanned"] == 1
    assert body["detections_found"] == 1
    assert body["incidents_created"] == 1
    assert len(body["incidents"]) == 1


def test_detect_requires_admin_or_analyst_role(app, client, incident_repo):
    app.dependency_overrides[get_current_user] = lambda: TokenPayload(
        sub="test-viewer", role="viewer", type="access"
    )
    app.dependency_overrides[get_incident_repository] = lambda: incident_repo
    app.dependency_overrides[get_log_search_service] = lambda: FakeLogSearchService()
    app.dependency_overrides[get_detection_service] = lambda: FakeDetectionService()
    app.dependency_overrides[get_incident_generation_service] = lambda: FakeIncidentGenerationService()
    response = client.post("/api/v1/detect", json={"limit": 100})
    app.dependency_overrides.clear()
    assert response.status_code == 403


def test_detect_validates_limit_bounds(authed_client):
    response = authed_client.post("/api/v1/detect", json={"limit": 0})
    assert response.status_code == 422


# --- /incidents ------------------------------------------------------------


def test_list_incidents_empty(authed_client):
    response = authed_client.get("/api/v1/incidents")
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 0
    assert body["items"] == []


def test_list_incidents_returns_seeded_data(authed_client, incident_repo):
    incident_repo.seed(_make_fake_incident())
    response = authed_client.get("/api/v1/incidents")
    assert response.status_code == 200
    assert response.json()["total"] == 1


def test_list_incidents_filters_by_status(authed_client, incident_repo):
    incident_repo.seed(_make_fake_incident(status="detected"))
    incident_repo.seed(_make_fake_incident(status="resolved"))
    response = authed_client.get("/api/v1/incidents", params={"status": "resolved"})
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert body["items"][0]["status"] == "resolved"


def test_get_incident_found(authed_client, incident_repo):
    incident = _make_fake_incident()
    incident_repo.seed(incident)
    response = authed_client.get(f"/api/v1/incidents/{incident.id}")
    assert response.status_code == 200
    assert response.json()["title"] == "Test Incident"


def test_get_incident_not_found(authed_client):
    response = authed_client.get(f"/api/v1/incidents/{uuid.uuid4()}")
    assert response.status_code == 404


def test_update_incident_status_success(authed_client, incident_repo):
    incident = _make_fake_incident(status="detected")
    incident_repo.seed(incident)
    response = authed_client.patch(f"/api/v1/incidents/{incident.id}", json={"status": "investigating"})
    assert response.status_code == 200
    assert response.json()["status"] == "investigating"


def test_update_incident_status_invalid_value_rejected(authed_client, incident_repo):
    incident = _make_fake_incident()
    incident_repo.seed(incident)
    response = authed_client.patch(f"/api/v1/incidents/{incident.id}", json={"status": "not_a_real_status"})
    assert response.status_code == 422


def test_update_incident_status_not_found(authed_client):
    response = authed_client.patch(f"/api/v1/incidents/{uuid.uuid4()}", json={"status": "resolved"})
    assert response.status_code == 404


def test_update_incident_status_requires_admin_or_analyst(app, client, incident_repo):
    incident = _make_fake_incident()
    incident_repo.seed(incident)
    app.dependency_overrides[get_current_user] = lambda: TokenPayload(
        sub="test-viewer", role="viewer", type="access"
    )
    app.dependency_overrides[get_incident_repository] = lambda: incident_repo
    response = client.patch(f"/api/v1/incidents/{incident.id}", json={"status": "resolved"})
    app.dependency_overrides.clear()
    assert response.status_code == 403


# --- /alerts ---------------------------------------------------------------


def test_list_alerts_excludes_resolved(authed_client, incident_repo):
    incident_repo.seed(_make_fake_incident(status="detected"))
    incident_repo.seed(_make_fake_incident(status="resolved"))
    response = authed_client.get("/api/v1/alerts")
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert body["items"][0]["status"] == "detected"


def test_alert_statistics(authed_client, incident_repo):
    incident_repo.seed(_make_fake_incident())
    response = authed_client.get("/api/v1/alerts/statistics")
    assert response.status_code == 200
    body = response.json()
    assert body["total_incidents"] == 1
    assert len(body["by_severity"]) == 1


def test_alerts_accessible_to_viewer_role(app, client, incident_repo):
    app.dependency_overrides[get_current_user] = lambda: TokenPayload(
        sub="test-viewer", role="viewer", type="access"
    )
    app.dependency_overrides[get_incident_repository] = lambda: incident_repo
    response = client.get("/api/v1/alerts")
    app.dependency_overrides.clear()
    assert response.status_code == 200