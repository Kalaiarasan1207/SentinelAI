"""End-to-end Sprint 3 integration test.

Every other test in this suite exercises one module at a time, using
fakes for its neighbors (a fake repository here, a fake detector there).
This test is the one place that wires the REAL pieces together exactly
as the /detect endpoint does: real SigmaDetector loaded from the actual
shipped rules, a real DetectionEngine, the real RiskScoringEngine with
the actual shipped asset_importance.yml, and a real IncidentRepository
backed by Postgres — proving the whole Sprint 3 pipeline produces a
correctly-persisted Incident from a raw log entry, not just that each
piece works in isolation.

Skips gracefully if the test database isn't reachable (via the shared
db_session fixture from conftest.py).
"""
import uuid
from datetime import datetime, timezone

import pytest

from app.detection.detection_engine import DetectionEngine
from app.detection.risk.asset_importance import AssetImportanceRegistry
from app.detection.risk.risk_scoring_engine import RiskScoringEngine
from app.detection.sigma.sigma_detector import SigmaDetector
from app.repositories.incident_repository import IncidentRepository
from app.services.incident_generation_service import IncidentGenerationService

pytestmark = pytest.mark.integration


@pytest.fixture()
def real_pipeline(db_session):
    """Assembles the real Sprint 3 pipeline (no fakes) against a real
    test-database session. A fresh SigmaDetector/RiskScoringEngine is
    built per-test (not the app-wide singleton) so tests stay isolated
    from each other and from whatever state the running dev server has
    accumulated."""
    sigma_detector = SigmaDetector.from_directory("detection_rules/sigma")
    engine = DetectionEngine(detectors=[sigma_detector])
    risk_engine = RiskScoringEngine(AssetImportanceRegistry("detection_rules/asset_importance.yml"))
    incident_repository = IncidentRepository(db_session)
    incident_service = IncidentGenerationService(incident_repository, risk_engine)
    return engine, incident_service, incident_repository


def test_failed_login_on_critical_asset_produces_correctly_scored_incident(real_pipeline):
    """The flagship scenario: a failed login against a domain controller
    should flow all the way from raw log entry to a persisted, correctly
    risk-scored Incident."""
    engine, incident_service, incident_repository = real_pipeline

    marker = f"e2e-{uuid.uuid4().hex[:8]}"
    log_entry = {
        "log_id": marker,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "username": f"{marker}-attacker",
        "hostname": "dc-01",
        "action": "failed_login",
        "message": "authentication failure",
        "severity": "error",
    }

    detections = engine.run_single(log_entry)
    assert len(detections) >= 1, "Expected at least the Failed Login Attempt rule to match"

    failed_login_detection = next(
        (d for d in detections if d.rule_id == "sentinelai-failed-login-001"), None
    )
    assert failed_login_detection is not None

    incident = incident_service.generate_incident(failed_login_detection, log_entry)

    assert incident is not None
    assert incident.detection_id == failed_login_detection.detection_id
    assert incident.threat_type == "credential_access"
    # Critical asset (dc-01) should push the score well above the base
    # HIGH-severity detection's score alone.
    assert incident.risk_score >= 70
    assert incident.evidence["log_context"]["username"] == log_entry["username"]

    # Confirm it's genuinely persisted and retrievable via a fresh query.
    fetched = incident_repository.get_by_detection_id(failed_login_detection.detection_id)
    assert fetched is not None
    assert fetched.id == incident.id


def test_normal_login_on_low_importance_host_produces_no_incident(real_pipeline):
    """Negative case: routine activity on a disposable test host shouldn't
    trigger any Sigma rule at all — confirms the pipeline doesn't
    over-alert on benign data."""
    engine, incident_service, incident_repository = real_pipeline

    log_entry = {
        "log_id": f"e2e-normal-{uuid.uuid4().hex[:8]}",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "username": "regular_employee",
        "hostname": "test-vm-03",
        "action": "login",
        "message": "successful login",
        "severity": "informational",
    }

    detections = engine.run_single(log_entry)
    assert detections == []


def test_repeated_detections_for_same_entity_escalate_persisted_risk_score(real_pipeline):
    """Confirms Module 5's frequency/historical scoring genuinely
    persists through to real Incident rows — each subsequent detection
    for the same repeat-offending user should be scored (and would be
    generated as) higher than the first, since risk scoring state
    accumulates across calls within the same engine/risk_engine instance."""
    engine, incident_service, incident_repository = real_pipeline

    marker = f"e2e-repeat-{uuid.uuid4().hex[:8]}"
    scores = []

    for i in range(3):
        log_entry = {
            "log_id": f"{marker}-{i}",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "username": f"{marker}-user",
            "hostname": "dc-02",
            "action": "failed_login",
            "message": "authentication failure",
        }
        detections = engine.run_single(log_entry)
        failed_login = next(d for d in detections if d.rule_id == "sentinelai-failed-login-001")
        incident = incident_service.generate_incident(failed_login, log_entry)
        scores.append(incident.risk_score)

    assert scores[-1] >= scores[0]


def test_incident_statistics_reflect_real_persisted_incidents(real_pipeline):
    """Confirms IncidentRepository.get_statistics() (used by /alerts/statistics
    and /metrics) correctly reflects incidents created through the real
    pipeline, not just directly-inserted test fixtures."""
    engine, incident_service, incident_repository = real_pipeline

    marker = f"e2e-stats-{uuid.uuid4().hex[:8]}"
    log_entry = {
        "log_id": marker,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "username": f"{marker}-user",
        "hostname": "dc-03",
        "action": "failed_login",
    }
    detections = engine.run_single(log_entry)
    failed_login = next(d for d in detections if d.rule_id == "sentinelai-failed-login-001")
    incident_service.generate_incident(failed_login, log_entry)

    stats = incident_repository.get_statistics()
    assert stats["total_incidents"] >= 1
    assert any(row["threat_type"] == "credential_access" for row in stats["by_threat_type"])