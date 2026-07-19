"""Detection service — the orchestration layer sitting between the REST
API (Module 7) and the DetectionEngine.

Module 1 scope: provide a clean, stable entry point
(`run_detection_on_logs`) that the API layer can call without knowing
anything about which detectors are registered or how the engine works
internally. Modules 2 and 4 will register concrete detectors (Sigma,
Isolation Forest) with the engine this service wraps — no changes to
this service's public interface should be needed when that happens.
"""
from typing import Any, Dict, List

from app.detection.detection_engine import DetectionEngine
from app.detection.detector_base import DetectionResult
from app.logging.logger import get_logger

logger = get_logger(__name__)


class DetectionService:
    def __init__(self, engine: DetectionEngine) -> None:
        self.engine = engine

    def run_detection_on_logs(self, log_entries: List[Dict[str, Any]]) -> List[DetectionResult]:
        """Run all registered, enabled detectors against a batch of
        already-normalized log entries (as produced by
        app.services.log_normalizer_service) and return every detection
        found, with severity/confidence/risk_score already populated."""
        if not log_entries:
            return []

        results = self.engine.run_batch(log_entries)
        logger.info(
            "DetectionService processed %d log entries -> %d detection(s)",
            len(log_entries),
            len(results),
        )
        return results

    def run_detection_on_single_log(self, log_entry: Dict[str, Any]) -> List[DetectionResult]:
        """Convenience wrapper for running detection on exactly one log
        entry (e.g. as part of an ingestion pipeline hook in a future sprint)."""
        return self.engine.run_single(log_entry)

    def registered_detector_names(self) -> List[str]:
        """Names of all detectors currently registered with the engine,
        regardless of enabled/disabled state — useful for diagnostics and
        the future rule-management endpoints (Module 3)."""
        return [d.name for d in self.engine.detectors]