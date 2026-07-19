"""AnomalyDetector — the concrete BaseDetector implementation that plugs
Isolation Forest anomaly scoring into the DetectionEngine built in
Module 1, alongside SigmaDetector (Module 2).

Two usage patterns are supported, matching how anomaly detection is
normally used in practice:
  1. A model was already trained and persisted (via `train()` or an
     earlier batch run) -> `detect_single` scores each new log entry
     against that existing model as it arrives.
  2. No model exists yet -> `detect_batch` trains one on the fly from
     the batch it's given (unsupervised: fit and score the same data),
     then persists it for future single-entry scoring. This means the
     very first sizeable batch of logs run through the engine bootstraps
     the model automatically, with no separate "training endpoint" required.
"""
from typing import Any, Dict, List, Optional

from app.detection.anomaly.exceptions import InsufficientTrainingDataError
from app.detection.anomaly.feature_extractor import FEATURE_NAMES, extract_features
from app.detection.anomaly.model_store import AnomalyModelStore
from app.detection.anomaly.model_trainer import AnomalyModelTrainer
from app.detection.confidence_calculator import calculate_anomaly_confidence
from app.detection.detector_base import BaseDetector, DetectionResult, DetectionSource
from app.logging.logger import get_logger

logger = get_logger(__name__)

#: Isolation Forest's own convention: predict() returns -1 for anomalies,
#: 1 for normal points. decision_function() centers around 0, with more
#: negative values indicating stronger anomalies.
_ANOMALY_PREDICTION_LABEL = -1
_DECISION_THRESHOLD = 0.0


class AnomalyDetector(BaseDetector):
    name = "isolation_forest_anomaly_detector"

    def __init__(
        self,
        model_store: AnomalyModelStore,
        trainer: AnomalyModelTrainer,
    ) -> None:
        self.model_store = model_store
        self.trainer = trainer
        self._model = None

    def _get_model(self):
        """Return the cached in-memory model if present, otherwise try
        loading a persisted one from disk."""
        if self._model is not None:
            return self._model
        self._model = self.model_store.load()
        return self._model

    def train_now(self, log_entries: List[Dict[str, Any]]) -> None:
        """Explicitly (re)train the model on the given log entries,
        replacing any existing one. Raises InsufficientTrainingDataError
        if too few entries are provided."""
        self._model = self.trainer.train(log_entries)

    def _score_entry(self, log_entry: Dict[str, Any], model) -> Optional[DetectionResult]:
        features = extract_features(log_entry)
        prediction = model.predict([features])[0]

        if prediction != _ANOMALY_PREDICTION_LABEL:
            return None

        anomaly_score = float(model.decision_function([features])[0])
        confidence = calculate_anomaly_confidence(anomaly_score, _DECISION_THRESHOLD)

        return DetectionResult(
            source=DetectionSource.ANOMALY_MODEL,
            log_id=log_entry.get("log_id"),
            description=f"Anomalous log entry detected (isolation score={anomaly_score:.4f})",
            anomaly_score=anomaly_score,
            confidence=confidence,
            matched_fields={"features": dict(zip(FEATURE_NAMES, features))},
            metadata={"model": "isolation_forest"},
        )

    def detect_single(self, log_entry: Dict[str, Any]) -> List[DetectionResult]:
        """Score one log entry against an already-trained model. Returns
        no detections (rather than training) if no model exists yet —
        training requires a batch of context, which a single log entry
        can't provide."""
        model = self._get_model()
        if model is None:
            return []

        result = self._score_entry(log_entry, model)
        return [result] if result else []

    def detect_batch(self, log_entries: List[Dict[str, Any]]) -> List[DetectionResult]:
        """Score a batch of log entries, training a model on the fly
        from this same batch if none exists yet."""
        model = self._get_model()

        if model is None:
            try:
                self.train_now(log_entries)
                model = self._model
            except InsufficientTrainingDataError as exc:
                logger.warning(
                    "Skipping anomaly detection for this batch: %s", exc
                )
                return []

        results: List[DetectionResult] = []
        for entry in log_entries:
            result = self._score_entry(entry, model)
            if result:
                results.append(result)
        return results