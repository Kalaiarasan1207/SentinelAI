"""Isolation Forest model training.

Trains scikit-learn's IsolationForest on a batch of normalized log
entries' extracted features, and persists the fitted model via
AnomalyModelStore. Kept separate from AnomalyDetector (the BaseDetector
implementation) so training can be triggered/tested independently of the
detection engine's request/response flow.
"""
from typing import Any, Dict, List

from sklearn.ensemble import IsolationForest

from app.detection.anomaly.exceptions import InsufficientTrainingDataError
from app.detection.anomaly.feature_extractor import extract_batch
from app.detection.anomaly.model_store import AnomalyModelStore
from app.logging.logger import get_logger

logger = get_logger(__name__)


class AnomalyModelTrainer:
    def __init__(
        self,
        model_store: AnomalyModelStore,
        *,
        contamination: float = 0.05,
        n_estimators: int = 100,
        random_state: int = 42,
        min_training_samples: int = 20,
    ) -> None:
        self.model_store = model_store
        self.contamination = contamination
        self.n_estimators = n_estimators
        self.random_state = random_state
        self.min_training_samples = min_training_samples

    def train(self, log_entries: List[Dict[str, Any]]) -> IsolationForest:
        """
        Extract features from `log_entries`, fit a fresh IsolationForest,
        persist it, and return the fitted model. Raises
        InsufficientTrainingDataError rather than silently training a
        low-quality model on too few samples.
        """
        if len(log_entries) < self.min_training_samples:
            raise InsufficientTrainingDataError(
                f"Need at least {self.min_training_samples} log entries to train an "
                f"anomaly model, got {len(log_entries)}"
            )

        features = extract_batch(log_entries)

        model = IsolationForest(
            contamination=self.contamination,
            n_estimators=self.n_estimators,
            random_state=self.random_state,
        )
        model.fit(features)

        self.model_store.save(model)
        logger.info(
            "Trained Isolation Forest on %d samples (contamination=%s, n_estimators=%d)",
            len(log_entries),
            self.contamination,
            self.n_estimators,
        )
        return model