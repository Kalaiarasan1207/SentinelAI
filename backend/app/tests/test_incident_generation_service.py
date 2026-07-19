"""Tests for IncidentGenerationService.

Uses a fake, in-memory repository (duck-typed to IncidentRepository's
interface) plus the real RiskScoringEngine and the real shipped
asset_importance.yml config, so these tests exercise genuine scoring and
threat-type derivation logic without needing a database.
"""
import pytest

from app.detection.detector_base import DetectionResult, DetectionSource, Severity
from app.detection.risk.asset_importance import AssetImportanceRegistry
from app.detection.risk.risk_scoring_engine import RiskScoringEngine
from app.services.incident_generation_service import IncidentGenerationService, _derive_threat_type


class FakeIncidentRepository:
    def __init__(self):
        self._by_id = {}
        self._by_detection_id = {}

    def get_by_detection_id(self, detection_id):
        return self._by_detection_id.get(detection_id)

    def create(self, incident):
        self._by_id[incident.id] = incident
        self._by_detection_id[incident.detection_id] = incident
        return incident


@pytest.fixture()
def service():
    repo = FakeIncidentRepository()
    risk_engine = RiskScoringEngine(AssetImportanceRegistry("detection_rules/asset_importance.yml"))
    return IncidentGenerationService(repo, risk_engine), repo


# --- threat_type derivation --------------------------------------------------


def test_derive_threat_type_from_sigma_attack_tag():
    detection = DetectionResult(
        source=DetectionSource.SIGMA_RULE,
        metadata={"tags": ["attack.credential_access", "attack.t1110"]},
    )
    assert _derive_threat_type(detection) == "credential_access"


def test_derive_threat_type_sigma_without_tags_falls_back():
    detection = DetectionResult(source=DetectionSource.SIGMA_RULE, metadata={})
    assert _derive_threat_type(detection) == "sigma_detection"


def test_derive_threat_type_anomaly_is_fixed_category():
    detection = DetectionResult(source=DetectionSource.ANOMALY_MODEL)
    assert _derive_threat_type(detection) == "anomalous_behavior"


# --- generate_incident --------------------------------------------------------


def test_generate_incident_creates_full_record(service):
    incident_service, repo = service
    detection = DetectionResult(
        source=DetectionSource.SIGMA_RULE,
        rule_id="sentinelai-failed-login-001",
        rule_level="high",
        severity=Severity.HIGH,
        confidence=0.9,
        description="Failed Login Attempt — Detects a failed login",
        log_id="log-1",
        matched_fields={"selection_action": {"action|contains": "failed_login"}},
        metadata={"tags": ["attack.credential_access"], "status": "stable"},
    )
    log_entry = {
        "log_id": "log-1",
        "timestamp": "2026-07-17T10:00:00Z",
        "source_ip": "10.0.0.5",
        "username": "alice",
        "hostname": "dc-01",
        "action": "failed_login",
        "message": "",
    }

    incident = incident_service.generate_incident(detection, log_entry)

    assert incident is not None
    assert incident.title == detection.description
    assert incident.detection_id == detection.detection_id
    assert incident.threat_type == "credential_access"
    assert 0 <= incident.risk_score <= 100
    assert "matched_fields" in incident.evidence
    assert incident.evidence["log_context"]["username"] == "alice"
    assert incident.timeline[0]["event"] == "detected"


def test_generate_incident_is_idempotent(service):
    incident_service, repo = service
    detection = DetectionResult(
        source=DetectionSource.SIGMA_RULE,
        rule_id="r1",
        severity=Severity.MEDIUM,
        confidence=0.6,
        log_id="log-1",
    )
    log_entry = {"log_id": "log-1", "username": "bob", "hostname": "web-01"}

    first = incident_service.generate_incident(detection, log_entry)
    second = incident_service.generate_incident(detection, log_entry)

    assert first.id == second.id
    assert len(repo._by_id) == 1


def test_generate_incident_severity_reflects_asset_importance(service):
    incident_service, _ = service
    detection = DetectionResult(
        source=DetectionSource.SIGMA_RULE,
        rule_id="r-critical-asset",
        severity=Severity.MEDIUM,
        confidence=0.75,
        log_id="log-x",
    )
    critical_asset_log = {"log_id": "log-x", "username": "attacker", "hostname": "dc-01"}
    incident = incident_service.generate_incident(detection, critical_asset_log)

    # A MEDIUM-severity detection against a critical asset should score
    # higher than the base severity alone would suggest.
    assert incident.risk_score > 50


# --- generate_incidents (batch) ----------------------------------------------


def test_generate_incidents_skips_detections_without_matching_log(service):
    incident_service, _ = service
    detection_missing = DetectionResult(
        source=DetectionSource.ANOMALY_MODEL, severity=Severity.MEDIUM, confidence=0.6, log_id="log-missing"
    )
    detection_present = DetectionResult(
        source=DetectionSource.SIGMA_RULE, rule_id="r-batch", severity=Severity.LOW,
        confidence=0.5, log_id="log-2",
    )
    log_entries_by_id = {"log-2": {"log_id": "log-2", "username": "carol", "hostname": "web-02"}}

    results = incident_service.generate_incidents(
        [detection_missing, detection_present], log_entries_by_id
    )

    assert len(results) == 1
    assert results[0].detection_id == detection_present.detection_id


def test_generate_incidents_empty_input_returns_empty(service):
    incident_service, _ = service
    assert incident_service.generate_incidents([], {}) == []