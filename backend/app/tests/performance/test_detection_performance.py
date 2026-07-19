"""Performance smoke tests.

These are deliberately loose "does this complete in a sane amount of
time" checks, not precise benchmarks — the goal is to catch a gross
performance regression (e.g. an accidental O(n^2) loop, or a forgotten
per-row database round-trip) before it reaches production, not to
enforce tight SLAs that would make the suite flaky on slower CI machines.

All thresholds are generous on purpose. No real database or OpenSearch
connection is required for these — they exercise pure in-process logic
(the DetectionEngine, RiskScoringEngine, and Isolation Forest training),
matching how a real /detect request spends most of its time once logs
have already been fetched.
"""
import os
import tempfile
import time
import uuid
from datetime import datetime, timedelta, timezone

import pytest

from app.detection.anomaly.anomaly_detector import AnomalyDetector
from app.detection.anomaly.model_store import AnomalyModelStore
from app.detection.anomaly.model_trainer import AnomalyModelTrainer
from app.detection.detection_engine import DetectionEngine
from app.detection.risk.asset_importance import AssetImportanceRegistry
from app.detection.risk.risk_scoring_engine import RiskScoringEngine
from app.detection.sigma.sigma_detector import SigmaDetector

pytestmark = pytest.mark.performance


def _make_synthetic_logs(count: int):
    base_time = datetime(2026, 7, 18, 9, 0, 0, tzinfo=timezone.utc)
    logs = []
    for i in range(count):
        is_suspicious = i % 20 == 0  # ~5% of logs trigger the failed-login rule
        logs.append(
            {
                "log_id": str(uuid.uuid4()),
                "timestamp": (base_time + timedelta(seconds=i)).isoformat(),
                "username": f"user_{i % 50}",
                "hostname": f"host-{i % 10}",
                "action": "failed_login" if is_suspicious else "login",
                "message": "authentication failure" if is_suspicious else "successful login",
                "severity": "error" if is_suspicious else "informational",
            }
        )
    return logs


def test_sigma_detection_over_500_logs_completes_quickly():
    """Sanity check: running the real Sigma rule set (loaded from the
    actual shipped rules) over 500 synthetic logs should take well under
    a few seconds — Sigma matching is simple field comparison, not
    something that should ever be slow at this scale."""
    sigma_detector = SigmaDetector.from_directory("detection_rules/sigma")
    engine = DetectionEngine(detectors=[sigma_detector])
    logs = _make_synthetic_logs(500)

    start = time.perf_counter()
    results = engine.run_batch(logs)
    elapsed = time.perf_counter() - start

    assert elapsed < 5.0, f"Sigma detection over 500 logs took {elapsed:.2f}s, expected < 5s"
    assert len(results) > 0, "Expected at least some of the planted failed-login logs to be flagged"


def test_risk_scoring_for_100_detections_completes_quickly():
    """Risk scoring involves in-memory frequency/historical tracking plus
    a hostname pattern match per call — 100 calls should be near-instant."""
    from app.detection.detector_base import DetectionResult, DetectionSource, Severity

    risk_engine = RiskScoringEngine(AssetImportanceRegistry("detection_rules/asset_importance.yml"))

    start = time.perf_counter()
    for i in range(100):
        detection = DetectionResult(
            source=DetectionSource.SIGMA_RULE,
            rule_id=f"rule-{i % 5}",
            severity=Severity.MEDIUM,
            confidence=0.7,
        )
        log_entry = {"username": f"user_{i}", "hostname": f"host-{i % 10}"}
        risk_engine.calculate(detection, log_entry)
    elapsed = time.perf_counter() - start

    assert elapsed < 2.0, f"Risk scoring 100 detections took {elapsed:.2f}s, expected < 2s"


def test_anomaly_model_training_on_200_samples_completes_quickly():
    """Isolation Forest training is the most computationally significant
    piece of Sprint 3 — 200 samples with default settings should still
    train in a few seconds on any reasonable machine."""
    with tempfile.TemporaryDirectory() as tmpdir:
        store = AnomalyModelStore(os.path.join(tmpdir, "model.joblib"))
        trainer = AnomalyModelTrainer(
            store, contamination=0.05, n_estimators=100, random_state=42, min_training_samples=20
        )
        logs = _make_synthetic_logs(200)

        start = time.perf_counter()
        trainer.train(logs)
        elapsed = time.perf_counter() - start

        assert elapsed < 10.0, f"Training on 200 samples took {elapsed:.2f}s, expected < 10s"


def test_anomaly_detection_scoring_100_logs_against_trained_model_is_fast():
    """Once a model exists, scoring individual log entries against it
    (the detect_single path used per-request in production) should be
    fast — no retraining should happen on this path."""
    with tempfile.TemporaryDirectory() as tmpdir:
        store = AnomalyModelStore(os.path.join(tmpdir, "model.joblib"))
        trainer = AnomalyModelTrainer(
            store, contamination=0.05, n_estimators=100, random_state=42, min_training_samples=20
        )
        detector = AnomalyDetector(store, trainer)
        training_logs = _make_synthetic_logs(50)
        detector.train_now(training_logs)

        scoring_logs = _make_synthetic_logs(100)

        start = time.perf_counter()
        for log in scoring_logs:
            detector.detect_single(log)
        elapsed = time.perf_counter() - start

        assert elapsed < 5.0, f"Scoring 100 logs took {elapsed:.2f}s, expected < 5s"


def test_full_detection_pipeline_100_logs_end_to_end_timing():
    """A rough end-to-end smoke test combining Sigma + risk scoring over
    a batch, approximating what a single /detect call with limit=100
    spends its time on (excluding the OpenSearch fetch itself, which is
    a separate network concern already covered by Sprint 2's tests)."""
    sigma_detector = SigmaDetector.from_directory("detection_rules/sigma")
    engine = DetectionEngine(detectors=[sigma_detector])
    risk_engine = RiskScoringEngine(AssetImportanceRegistry("detection_rules/asset_importance.yml"))
    logs = _make_synthetic_logs(100)
    logs_by_id = {log["log_id"]: log for log in logs}

    start = time.perf_counter()
    detections = engine.run_batch(logs)
    for detection in detections:
        log_entry = logs_by_id.get(detection.log_id, {})
        risk_engine.calculate(detection, log_entry)
    elapsed = time.perf_counter() - start

    assert elapsed < 5.0, f"Full detection+scoring pipeline over 100 logs took {elapsed:.2f}s, expected < 5s"