"""Anomaly model persistence.

Wraps joblib save/load behind a small interface so the rest of the
anomaly detection code never touches joblib or file paths directly —
mirrors the separation already used for OpenSearch (app.search) and
Sigma rules (app.detection.sigma): storage concerns stay isolated from
detection logic.
"""
import os
from typing import Any, Optional

import joblib

from app.logging.logger import get_logger

logger = get_logger(__name__)


class AnomalyModelStore:
    def __init__(self, model_path: str) -> None:
        self.model_path = model_path

    def exists(self) -> bool:
        return os.path.isfile(self.model_path)

    def save(self, model: Any) -> None:
        directory = os.path.dirname(self.model_path)
        if directory:
            os.makedirs(directory, exist_ok=True)
        joblib.dump(model, self.model_path)
        logger.info("Anomaly model saved to %s", self.model_path)

    def load(self) -> Optional[Any]:
        if not self.exists():
            return None
        try:
            model = joblib.load(self.model_path)
            logger.info("Anomaly model loaded from %s", self.model_path)
            return model
        except Exception as exc:  # noqa: BLE001 - a corrupt model file must not crash the app
            logger.error("Failed to load anomaly model from %s: %s", self.model_path, exc, exc_info=True)
            return None