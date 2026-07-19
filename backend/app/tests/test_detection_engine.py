"""Unit tests for the Sprint 3 Module 1 detection engine framework.

Uses a minimal FakeDetector (not Sigma/Isolation Forest, which don't
exist until Modules 2 and 4) purely to exercise the engine's
orchestration logic: registration, enable/disable, error isolation, and
severity/confidence/risk_score finalization.
"""
from typing import Any, Dict, List

from app.detection.confidence_calculator import (
    calculate_anomaly_confidence,
    calculate_rule_based_confidence,
)
from app.detection.detection_engine import DetectionEngine
from app.detection.detection_service import DetectionService
from app.detection.detector_base import BaseDetector, DetectionResult, DetectionSource, Severity
from app.detection.risk_scoring import calculate_base_risk_score
from app.detection.severity_calculator import (
    severity_from_confidence,
    severity_from_rule_level,
    severity_rank,
)


class FakeSigmaLikeDetector(BaseDetector):
    """Fires a detection whenever a log's 'action' field equals 'failed_login'."""

    name = "fake_sigma_like_detector"

    def detect_single(self, log_entry: Dict[str, Any]) -> List[DetectionResult]:
        if log_entry.get("action") == "failed_login":
            return [
                DetectionResult(
                    source=DetectionSource.SIGMA_RULE,
                    rule_id="fake-rule-001",
                    rule_level="high",
                    description="Failed login detected",
                    matched_fields={"action": "failed_login"},
                )
            ]
        return []


class FakeAlwaysFailsDetector(BaseDetector):
    """Simulates a broken detector to verify engine error isolation."""

    name = "fake_broken_detector"

    def detect_single(self, log_entry: Dict[str, Any]) -> List[DetectionResult]:
        raise RuntimeError("intentional failure for testing")


class FakeAnomalyLikeDetector(BaseDetector):
    """Fires a detection with only a confidence score set, no rule level —
    simulating what an anomaly-based detector (Module 4) would produce."""

    name = "fake_anomaly_like_detector"

    def detect_single(self, log_entry: Dict[str, Any]) -> List[DetectionResult]:
        if log_entry.get("bytes_transferred", 0) > 10_000_000:
            return [
                DetectionResult(
                    source=DetectionSource.ANOMALY_MODEL,
                    description="Unusually large data transfer",
                    confidence=0.82,
                    anomaly_score=-0.6,
                )
            ]
        return []


# --- Calculator tests -------------------------------------------------


def test_rule_based_confidence_full_match_critical_level():
    confidence = calculate_rule_based_confidence(
        matched_field_count=3, total_condition_count=3, rule_level="critical"
    )
    assert confidence == 1.0


def test_rule_based_confidence_partial_match_lowers_score():
    full = calculate_rule_based_confidence(3, 3, "high")
    partial = calculate_rule_based_confidence(1, 3, "high")
    assert partial < full


def test_rule_based_confidence_zero_conditions_returns_zero():
    assert calculate_rule_based_confidence(0, 0, "high") == 0.0


def test_anomaly_confidence_further_below_threshold_is_higher():
    near = calculate_anomaly_confidence(anomaly_score=-0.1, threshold=0.0)
    far = calculate_anomaly_confidence(anomaly_score=-0.9, threshold=0.0)
    assert far > near


def test_severity_from_rule_level_maps_known_levels():
    assert severity_from_rule_level("critical") == Severity.CRITICAL
    assert severity_from_rule_level("HIGH") == Severity.HIGH
    assert severity_from_rule_level("unknown-level") == Severity.MEDIUM
    assert severity_from_rule_level(None) == Severity.MEDIUM


def test_severity_from_confidence_thresholds():
    assert severity_from_confidence(0.95) == Severity.CRITICAL
    assert severity_from_confidence(0.8) == Severity.HIGH
    assert severity_from_confidence(0.6) == Severity.MEDIUM
    assert severity_from_confidence(0.3) == Severity.LOW
    assert severity_from_confidence(0.1) == Severity.INFORMATIONAL


def test_severity_rank_orders_critical_first():
    assert severity_rank(Severity.CRITICAL) < severity_rank(Severity.HIGH)
    assert severity_rank(Severity.HIGH) < severity_rank(Severity.MEDIUM)


def test_base_risk_score_monotonic_with_severity():
    low_conf_critical = calculate_base_risk_score(Severity.CRITICAL, 0.0)
    high_conf_low = calculate_base_risk_score(Severity.LOW, 1.0)
    assert low_conf_critical > high_conf_low


def test_base_risk_score_within_bounds():
    for severity in Severity:
        for confidence in (0.0, 0.5, 1.0):
            score = calculate_base_risk_score(severity, confidence)
            assert 0 <= score <= 100


# --- Engine tests -------------------------------------------------------


def test_engine_runs_matching_detector_and_finalizes_fields():
    engine = DetectionEngine(detectors=[FakeSigmaLikeDetector()])
    results = engine.run_single({"log_id": "log-1", "action": "failed_login"})

    assert len(results) == 1
    result = results[0]
    assert result.detector_name == "fake_sigma_like_detector"
    assert result.log_id == "log-1"
    assert result.severity == Severity.HIGH
    assert result.confidence is not None
    assert result.risk_score is not None


def test_engine_returns_empty_for_non_matching_log():
    engine = DetectionEngine(detectors=[FakeSigmaLikeDetector()])
    results = engine.run_single({"log_id": "log-2", "action": "login"})
    assert results == []


def test_engine_skips_disabled_detectors():
    detector = FakeSigmaLikeDetector()
    detector.enabled = False
    engine = DetectionEngine(detectors=[detector])
    results = engine.run_single({"log_id": "log-3", "action": "failed_login"})
    assert results == []


def test_engine_isolates_detector_errors():
    engine = DetectionEngine(detectors=[FakeAlwaysFailsDetector(), FakeSigmaLikeDetector()])
    # The broken detector should not prevent the working one from running.
    results = engine.run_single({"log_id": "log-4", "action": "failed_login"})
    assert len(results) == 1
    assert results[0].detector_name == "fake_sigma_like_detector"


def test_engine_finalizes_anomaly_style_detection_without_rule_level():
    engine = DetectionEngine(detectors=[FakeAnomalyLikeDetector()])
    results = engine.run_single({"log_id": "log-5", "bytes_transferred": 50_000_000})
    assert len(results) == 1
    result = results[0]
    assert result.confidence == 0.82
    assert result.severity == severity_from_confidence(0.82)
    assert result.risk_score is not None


def test_engine_run_batch_processes_all_entries():
    engine = DetectionEngine(detectors=[FakeSigmaLikeDetector()])
    logs = [
        {"log_id": "a", "action": "login"},
        {"log_id": "b", "action": "failed_login"},
        {"log_id": "c", "action": "failed_login"},
    ]
    results = engine.run_batch(logs)
    assert len(results) == 2
    assert {r.log_id for r in results} == {"b", "c"}


def test_register_detector_adds_to_engine():
    engine = DetectionEngine()
    assert engine.detectors == []
    engine.register_detector(FakeSigmaLikeDetector())
    assert len(engine.detectors) == 1


def test_same_log_and_rule_produce_identical_detection_id_across_runs():
    """Regression test for a real bug: detection_id was originally a
    random UUID, meaning re-running detection over the same log entry
    (e.g. clicking 'Run Detection' repeatedly in the UI without new
    logs) created a brand-new incident every time instead of recognizing
    it as the same detection. detection_id must be deterministic, keyed
    on (log_id, rule_id/detector_name, source), so IncidentGenerationService's
    get_by_detection_id dedup check actually works across repeated runs."""
    engine = DetectionEngine(detectors=[FakeSigmaLikeDetector()])
    log_entry = {"log_id": "log-stable", "action": "failed_login"}

    first_run = engine.run_single(log_entry)
    second_run = engine.run_single(log_entry)
    third_run = engine.run_single(log_entry)

    assert first_run[0].detection_id == second_run[0].detection_id == third_run[0].detection_id


def test_different_log_id_produces_different_detection_id():
    engine = DetectionEngine(detectors=[FakeSigmaLikeDetector()])
    result_a = engine.run_single({"log_id": "log-a", "action": "failed_login"})
    result_b = engine.run_single({"log_id": "log-b", "action": "failed_login"})

    assert result_a[0].detection_id != result_b[0].detection_id


# --- Service tests -------------------------------------------------------


def test_detection_service_run_detection_on_logs():
    engine = DetectionEngine(detectors=[FakeSigmaLikeDetector()])
    service = DetectionService(engine)

    logs = [{"log_id": "x", "action": "failed_login"}, {"log_id": "y", "action": "login"}]
    results = service.run_detection_on_logs(logs)

    assert len(results) == 1
    assert results[0].log_id == "x"


def test_detection_service_empty_logs_returns_empty():
    engine = DetectionEngine(detectors=[FakeSigmaLikeDetector()])
    service = DetectionService(engine)
    assert service.run_detection_on_logs([]) == []


def test_detection_service_registered_detector_names():
    engine = DetectionEngine(detectors=[FakeSigmaLikeDetector(), FakeAnomalyLikeDetector()])
    service = DetectionService(engine)
    names = service.registered_detector_names()
    assert "fake_sigma_like_detector" in names
    assert "fake_anomaly_like_detector" in names