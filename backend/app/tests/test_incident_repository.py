"""Integration tests for IncidentRepository — run against a real
PostgreSQL test database, not mocks."""
from datetime import datetime, timezone

import pytest

from app.models.incident import Incident
from app.repositories.incident_repository import IncidentRepository

pytestmark = pytest.mark.integration


def _make_incident(**overrides) -> Incident:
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
        timeline=[{"timestamp": datetime.now(timezone.utc).isoformat(), "event": "detected"}],
    )
    defaults.update(overrides)
    return Incident(**defaults)


def test_create_persists_full_incident_record(db_session):
    repo = IncidentRepository(db_session)
    incident = repo.create(_make_incident(detection_id="det-create-1"))

    fetched = repo.get_by_id(incident.id)
    assert fetched is not None
    assert fetched.threat_type == "credential_access"
    assert fetched.risk_score == 75
    assert fetched.evidence == {"matched_fields": {}}


def test_get_by_detection_id_finds_incident(db_session):
    repo = IncidentRepository(db_session)
    repo.create(_make_incident(detection_id="det-lookup-1"))

    found = repo.get_by_detection_id("det-lookup-1")
    assert found is not None
    assert found.detection_id == "det-lookup-1"


def test_get_by_detection_id_returns_none_when_missing(db_session):
    repo = IncidentRepository(db_session)
    assert repo.get_by_detection_id("nonexistent-detection-id") is None


def test_list_recent_orders_by_created_at_desc(db_session):
    repo = IncidentRepository(db_session)
    repo.create(_make_incident(detection_id="det-order-1", title="First"))
    repo.create(_make_incident(detection_id="det-order-2", title="Second"))

    recent = repo.list_recent(limit=10)
    titles = [i.title for i in recent]
    assert titles.index("Second") < titles.index("First")


def test_list_by_status_filters_correctly(db_session):
    repo = IncidentRepository(db_session)
    repo.create(_make_incident(detection_id="det-status-1", status="detected"))
    repo.create(_make_incident(detection_id="det-status-2", status="resolved"))

    detected_only = repo.list_by_status("detected")
    assert all(i.status == "detected" for i in detected_only)
    assert any(i.detection_id == "det-status-1" for i in detected_only)
    assert not any(i.detection_id == "det-status-2" for i in detected_only)


def test_update_status_appends_timeline_entry(db_session):
    repo = IncidentRepository(db_session)
    incident = repo.create(_make_incident(detection_id="det-timeline-1"))
    original_timeline_length = len(incident.timeline)

    updated = repo.update_status(incident, "investigating")

    assert updated.status == "investigating"
    assert len(updated.timeline) == original_timeline_length + 1
    assert updated.timeline[-1]["event"] == "status_changed"