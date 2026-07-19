"""Tests for the Sprint 3 Module 4 anomaly detection engine.

Uses temporary directories for model persistence (never touches the
real detection_models/ path) and trains real, small IsolationForest
models on synthetic data with deliberately planted anomalies — these are
genuine ML assertions (does the model actually separate normal from
anomalous data), not just interface/mock checks.
"""
import os
import tempfile
from datetime import datetime, timedelta

import pytest

from app.detection.anomaly.exceptions import InsufficientTrainingDataError
from app.detection.anomaly.feature_extractor import FEATURE_NAMES, extract_batch, extract_features
from app.detection.anomaly.model_store import AnomalyModelStore
from app.detection.anomaly.model_trainer import AnomalyModelTrainer
from app.detection.anomaly.anomaly_detector import AnomalyDetector
from app.detection.detector_base import DetectionSource


# --- Feature extractor ---------------------------------------------------


def test_extract_features_returns_fixed_length_vector():
    log_entry = {"timestamp": "2026-07-14T14:00:00Z", "message": "test"}
    features = extract_features(log_entry)
    assert len(features) == len(FEATURE_NAMES)


def test_extract_features_hour_of_day():
    log_entry = {"timestamp": "2026-07-14T14:30:00Z"}
    features = extract_features(log_entry)
    assert features[FEATURE_NAMES.index("hour_of_day")] == 14.0


def test_extract_features_has_source_ip_flag():
    with_ip = extract_features({"source_ip": "10.0.0.1"})
    without_ip = extract_features({})
    idx = FEATURE_NAMES.index("has_source_ip")
    assert with_ip[idx] == 1.0
    assert without_ip[idx] == 0.0


def test_extract_features_handles_empty_log_entry():
    features = extract_features({})
    assert len(features) == len(FEATURE_NAMES)
    assert all(isinstance(f, float) for f in features)


def test_extract_features_severity_score_ordering():
    critical = extract_features({"severity": "critical"})
    informational = extract_features({"severity": "informational"})
    idx = FEATURE_NAMES.index("severity_score")
    assert critical[idx] > informational[idx]


def test_extract_batch_preserves_order():
    logs = [{"username": "a"}, {"username": "bb"}, {"username": "ccc"}]
    batch = extract_batch(logs)
    idx = FEATURE_NAMES.index("username_length")
    assert [row[idx] for row in batch] == [1.0, 2.0, 3.0]


# --- Model store -----------------------------------------------------------


def test_model_store_reports_missing_model():
    with tempfile.TemporaryDirectory() as tmpdir:
        store = AnomalyModelStore(os.path.join(tmpdir, "model.joblib"))
        assert store.exists() is False
        assert store.load() is None


def test_model_store_save_and_load_roundtrip():
    with tempfile.TemporaryDirectory() as tmpdir:
        store = AnomalyModelStore(os.path.join(tmpdir, "nested", "model.joblib"))
        store.save({"fake": "model"})
        assert store.exists() is True
        assert store.load() == {"fake": "model"}


def test_model_store_creates_parent_directories():
    with tempfile.TemporaryDirectory() as tmpdir:
        nested_path = os.path.join(tmpdir, "a", "b", "c", "model.joblib")
        store = AnomalyModelStore(nested_path)
        store.save({"x": 1})
        assert os.path.isfile(nested_path)


# --- Fixtures for realistic training data -----------------------------------


def _make_normal_logs(count: int):
    base_time = datetime(2026, 7, 14, 9, 0, 0)
    return [
        {
            "log_id": f"normal-{i}",
            "timestamp": (base_time + timedelta(minutes=i * 5)).isoformat(),
            "message": "user logged in successfully",
            "raw_log": "{}",
            "source_ip": "192.168.1.10",
            "destination_ip": None,
            "severity": "informational",
            "username": "alice",
            "action": "login",
        }
        for i in range(count)
    ]


def _make_anomalous_logs(count: int):
    return [
        {
            "log_id": f"anomaly-{i}",
            "timestamp": datetime(2026, 7, 14, 3, 0, 0).isoformat(),
            "message": "X" * 5000,
            "raw_log": "Y" * 5000,
            "source_ip": None,
            "destination_ip": None,
            "severity": "critical",
            "username": "unknown_service_account_xyz_123456",
            "action": "unusual_bulk_export_operation",
        }
        for i in range(count)
    ]


@pytest.fixture()
def trainer_and_store():
    with tempfile.TemporaryDirectory() as tmpdir:
        store = AnomalyModelStore(os.path.join(tmpdir, "model.joblib"))
        trainer = AnomalyModelTrainer(
            store, contamination=0.15, n_estimators=50, random_state=42, min_training_samples=10
        )
        yield trainer, store


# --- Model trainer -----------------------------------------------------------


def test_trainer_raises_on_insufficient_data(trainer_and_store):
    trainer, _ = trainer_and_store
    with pytest.raises(InsufficientTrainingDataError):
        trainer.train(_make_normal_logs(5))


def test_trainer_trains_and_persists_model(trainer_and_store):
    trainer, store = trainer_and_store
    logs = _make_normal_logs(27) + _make_anomalous_logs(3)
    model = trainer.train(logs)
    assert model is not None
    assert store.exists() is True


# --- AnomalyDetector: real end-to-end ML behavior --------------------------


def test_detector_batch_mode_trains_and_flags_planted_anomalies(trainer_and_store):
    trainer, store = trainer_and_store
    detector = AnomalyDetector(store, trainer)

    normal_logs = _make_normal_logs(27)
    anomalous_logs = _make_anomalous_logs(3)
    all_logs = normal_logs + anomalous_logs

    results = detector.detect_batch(all_logs)
    detected_ids = {r.log_id for r in results}

    # The model should flag at least the planted anomalies (it may also
    # flag a small number of borderline normal points depending on
    # contamination — that's expected/acceptable for Isolation Forest).
    assert {"anomaly-0", "anomaly-1", "anomaly-2"}.issubset(detected_ids)


def test_detector_results_have_required_fields(trainer_and_store):
    trainer, store = trainer_and_store
    detector = AnomalyDetector(store, trainer)
    all_logs = _make_normal_logs(27) + _make_anomalous_logs(3)

    results = detector.detect_batch(all_logs)
    assert len(results) > 0
    for result in results:
        assert result.source == DetectionSource.ANOMALY_MODEL
        assert result.confidence is not None
        assert result.anomaly_score is not None
        assert "features" in result.matched_fields


def test_detector_single_mode_uses_persisted_model_after_batch_training(trainer_and_store):
    trainer, store = trainer_and_store
    detector = AnomalyDetector(store, trainer)
    all_logs = _make_normal_logs(27) + _make_anomalous_logs(3)
    detector.detect_batch(all_logs)  # bootstraps + persists the model

    # A fresh detector instance (simulating a new process) should load
    # the persisted model rather than needing to retrain.
    fresh_detector = AnomalyDetector(store, trainer)
    assert fresh_detector._model is None
    fresh_detector.detect_single(all_logs[0])
    assert fresh_detector._model is not None


def test_detector_single_mode_returns_empty_when_no_model_exists(trainer_and_store):
    trainer, store = trainer_and_store
    detector = AnomalyDetector(store, trainer)
    results = detector.detect_single(_make_normal_logs(1)[0])
    assert results == []


def test_train_now_explicitly_retrains(trainer_and_store):
    trainer, store = trainer_and_store
    detector = AnomalyDetector(store, trainer)
    logs = _make_normal_logs(27) + _make_anomalous_logs(3)
    detector.train_now(logs)
    assert detector._model is not None
    assert store.exists() is True


def test_train_now_raises_on_insufficient_data(trainer_and_store):
    trainer, store = trainer_and_store
    detector = AnomalyDetector(store, trainer)
    with pytest.raises(InsufficientTrainingDataError):
        detector.train_now(_make_normal_logs(3))


def test_detect_batch_skips_gracefully_on_insufficient_data(trainer_and_store):
    trainer, store = trainer_and_store
    detector = AnomalyDetector(store, trainer)
    results = detector.detect_batch(_make_normal_logs(3))
    assert results == []