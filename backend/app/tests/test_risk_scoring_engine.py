"""Tests for the Sprint 3 Module 5 risk scoring engine.

Uses the real shipped asset_importance.yml config (not a mock) to verify
pattern matching, and exercises realistic multi-factor scenarios end to
end: repeated attacks against critical assets should score higher than
first-time events against low-importance ones.
"""
import tempfile

import pytest

from app.detection.detector_base import DetectionResult, DetectionSource, Severity
from app.detection.risk.asset_importance import AssetImportanceRegistry
from app.detection.risk.event_frequency_tracker import EventFrequencyTracker
from app.detection.risk.historical_behavior_tracker import HistoricalBehaviorTracker
from app.detection.risk.risk_scoring_engine import RiskScoringEngine, severity_from_score


# --- AssetImportanceRegistry (against the real shipped config) ------------


@pytest.fixture()
def registry():
    return AssetImportanceRegistry("detection_rules/asset_importance.yml")


def test_domain_controller_pattern_is_critical(registry):
    assert registry.get_importance("dc-01") == "critical"


def test_prod_db_pattern_is_critical(registry):
    assert registry.get_importance("prod-db-primary") == "critical"


def test_prod_pattern_is_high(registry):
    assert registry.get_importance("prod-web-02") == "high"


def test_test_pattern_is_low(registry):
    assert registry.get_importance("test-vm-1") == "low"


def test_unmatched_hostname_uses_default(registry):
    assert registry.get_importance("some-random-host") == "medium"


def test_missing_hostname_uses_default(registry):
    assert registry.get_importance(None) == "medium"


def test_matching_is_case_insensitive(registry):
    assert registry.get_importance("DC-01") == "critical"


def test_importance_weight_mapping(registry):
    assert registry.get_importance_weight("dc-01") == 20
    assert registry.get_importance_weight("test-vm-1") == 0


def test_missing_config_file_falls_back_gracefully():
    registry = AssetImportanceRegistry("/nonexistent/path/config.yml")
    assert registry.get_importance("anything") == "medium"


def test_invalid_yaml_falls_back_gracefully():
    with tempfile.NamedTemporaryFile(mode="w", suffix=".yml", delete=False) as f:
        f.write("assets: [unclosed")
        path = f.name
    registry = AssetImportanceRegistry(path)
    assert registry.get_importance("anything") == "medium"


# --- EventFrequencyTracker -------------------------------------------------


def test_frequency_tracker_counts_occurrences():
    tracker = EventFrequencyTracker(window_minutes=60)
    assert tracker.record_and_count("key1") == 1
    assert tracker.record_and_count("key1") == 2
    assert tracker.record_and_count("key1") == 3


def test_frequency_tracker_keys_are_independent():
    tracker = EventFrequencyTracker(window_minutes=60)
    tracker.record_and_count("key1")
    assert tracker.record_and_count("key2") == 1


def test_frequency_tracker_count_without_recording():
    tracker = EventFrequencyTracker(window_minutes=60)
    tracker.record_and_count("key1")
    tracker.record_and_count("key1")
    assert tracker.count("key1") == 2
    assert tracker.count("key1") == 2  # calling count() again doesn't increment


def test_frequency_tracker_reset():
    tracker = EventFrequencyTracker(window_minutes=60)
    tracker.record_and_count("key1")
    tracker.reset()
    assert tracker.count("key1") == 0


# --- HistoricalBehaviorTracker ----------------------------------------------


def test_historical_tracker_counts_per_entity():
    tracker = HistoricalBehaviorTracker()
    assert tracker.record_and_count("alice") == 1
    assert tracker.record_and_count("alice") == 2


def test_historical_tracker_none_entity_returns_zero():
    tracker = HistoricalBehaviorTracker()
    assert tracker.record_and_count(None) == 0
    assert tracker.record_and_count("") == 0


def test_historical_tracker_entities_are_independent():
    tracker = HistoricalBehaviorTracker()
    tracker.record_and_count("alice")
    assert tracker.record_and_count("bob") == 1


# --- severity_from_score ----------------------------------------------------


def test_severity_from_score_thresholds():
    assert severity_from_score(95) == Severity.CRITICAL
    assert severity_from_score(90) == Severity.CRITICAL
    assert severity_from_score(89) == Severity.HIGH
    assert severity_from_score(70) == Severity.HIGH
    assert severity_from_score(69) == Severity.MEDIUM
    assert severity_from_score(50) == Severity.MEDIUM
    assert severity_from_score(49) == Severity.LOW
    assert severity_from_score(25) == Severity.LOW
    assert severity_from_score(24) == Severity.INFORMATIONAL
    assert severity_from_score(0) == Severity.INFORMATIONAL


# --- RiskScoringEngine: realistic end-to-end scenarios ----------------------


@pytest.fixture()
def engine():
    return RiskScoringEngine(AssetImportanceRegistry("detection_rules/asset_importance.yml"))


def test_first_time_medium_detection_on_low_importance_host_is_moderate(engine):
    detection = DetectionResult(
        source=DetectionSource.SIGMA_RULE,
        rule_id="rule-A",
        severity=Severity.MEDIUM,
        confidence=0.75,
    )
    log_entry = {"username": "first_time_user", "hostname": "test-vm-01"}
    result = engine.calculate(detection, log_entry)

    assert result.score < 80
    assert result.asset_importance == "low"
    assert result.asset_bonus == 0


def test_repeated_attack_on_critical_asset_escalates_score(engine):
    detection = DetectionResult(
        source=DetectionSource.SIGMA_RULE,
        rule_id="rule-B",
        severity=Severity.MEDIUM,
        confidence=0.75,
    )
    log_entry = {"username": "suspicious_user", "hostname": "dc-01"}

    scores = [engine.calculate(detection, log_entry).score for _ in range(5)]

    assert scores[-1] > scores[0]
    assert scores[-1] >= 70


def test_critical_severity_full_confidence_scores_near_maximum(engine):
    detection = DetectionResult(
        source=DetectionSource.SIGMA_RULE,
        rule_id="rule-C",
        severity=Severity.CRITICAL,
        confidence=1.0,
    )
    log_entry = {"username": "attacker", "hostname": "prod-db-primary"}
    result = engine.calculate(detection, log_entry)

    assert result.score >= 90
    assert result.severity == Severity.CRITICAL


def test_score_never_exceeds_100_even_with_heavy_stacking(engine):
    detection = DetectionResult(
        source=DetectionSource.SIGMA_RULE,
        rule_id="rule-D",
        severity=Severity.CRITICAL,
        confidence=1.0,
    )
    log_entry = {"username": "repeat_attacker", "hostname": "dc-02"}

    result = None
    for _ in range(20):
        result = engine.calculate(detection, log_entry)

    assert result.score <= 100


def test_anomaly_detection_without_rule_id_scores_correctly(engine):
    detection = DetectionResult(
        source=DetectionSource.ANOMALY_MODEL,
        detector_name="isolation_forest_anomaly_detector",
        severity=Severity.HIGH,
        confidence=0.8,
    )
    log_entry = {"source_ip": "10.0.0.99", "hostname": "web-01"}
    result = engine.calculate(detection, log_entry)

    assert result.score > 0


def test_entity_key_prefers_username_over_source_ip(engine):
    log_entry = {"username": "alice", "source_ip": "10.0.0.1"}
    assert engine._entity_key(log_entry) == "alice"


def test_entity_key_falls_back_to_source_ip(engine):
    log_entry = {"source_ip": "10.0.0.1"}
    assert engine._entity_key(log_entry) == "10.0.0.1"


def test_result_breakdown_fields_are_populated(engine):
    detection = DetectionResult(
        source=DetectionSource.SIGMA_RULE,
        rule_id="rule-E",
        severity=Severity.LOW,
        confidence=0.5,
    )
    result = engine.calculate(detection, {"username": "test_user", "hostname": "some-host"})

    assert result.base_score is not None
    assert result.frequency_count >= 1
    assert result.historical_count >= 1
    assert result.asset_importance is not None