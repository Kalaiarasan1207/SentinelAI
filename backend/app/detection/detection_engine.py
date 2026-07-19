"""Detection engine — runs a set of registered detectors over normalized
log entries and ensures every DetectionResult has severity, confidence,
and risk_score filled in before returning.

Detectors are allowed (but not required) to set severity/confidence
themselves — e.g. a Sigma rule detector already knows its rule's
declared `level` and can set `rule_level` on the result. The engine only
fills in whatever a detector left blank, using the calculator modules, so
detector implementations stay focused purely on "did this match?" rather
than also reimplementing scoring logic.
"""
import hashlib
from typing import Any, Dict, List

from app.detection.confidence_calculator import calculate_rule_based_confidence
from app.detection.detector_base import BaseDetector, DetectionResult, DetectionSource, Severity
from app.detection.risk_scoring import calculate_base_risk_score
from app.detection.severity_calculator import severity_from_confidence, severity_from_rule_level
from app.logging.logger import get_logger

logger = get_logger(__name__)


def _make_deterministic_detection_id(result: DetectionResult) -> str:
    """
    Derive a stable detection_id from (log_id, rule/detector identity,
    source) rather than a random UUID. This is what makes incident
    generation's deduplication (IncidentGenerationService checking
    get_by_detection_id) actually work: re-running detection over a log
    entry that was already scanned and already matched the same rule
    must produce the SAME detection_id every time, so it resolves to the
    existing incident instead of silently creating a duplicate one on
    every re-scan.
    """
    identity_component = result.rule_id or result.detector_name or "unknown"
    key = f"{result.log_id}:{identity_component}:{result.source.value}"
    return hashlib.sha256(key.encode("utf-8")).hexdigest()[:32]


class DetectionEngine:
    def __init__(self, detectors: List[BaseDetector] | None = None) -> None:
        self._detectors: List[BaseDetector] = list(detectors or [])

    def register_detector(self, detector: BaseDetector) -> None:
        self._detectors.append(detector)

    @property
    def detectors(self) -> List[BaseDetector]:
        return list(self._detectors)

    def _active_detectors(self) -> List[BaseDetector]:
        return [d for d in self._detectors if d.enabled]

    def _finalize(self, result: DetectionResult) -> DetectionResult:
        """Fill in severity/confidence/risk_score/detection_id if a
        detector left them unset. Called only after log_id and
        detector_name have already been assigned by the caller, so the
        deterministic detection_id can be computed from complete
        identity information."""
        result.detection_id = _make_deterministic_detection_id(result)

        if result.confidence is None:
            if result.source == DetectionSource.SIGMA_RULE:
                # Without per-field match counts the engine can't compute
                # a precise ratio; fall back to a level-only confidence
                # estimate. Detectors that *do* have match details should
                # set `confidence` themselves via
                # calculate_rule_based_confidence for a more precise score.
                result.confidence = calculate_rule_based_confidence(
                    matched_field_count=1, total_condition_count=1, rule_level=result.rule_level
                )
            else:
                result.confidence = 0.5

        if result.severity is None:
            if result.source == DetectionSource.SIGMA_RULE:
                result.severity = severity_from_rule_level(result.rule_level)
            else:
                result.severity = severity_from_confidence(result.confidence)

        if result.risk_score is None:
            result.risk_score = calculate_base_risk_score(result.severity, result.confidence)

        return result

    def run_single(self, log_entry: Dict[str, Any]) -> List[DetectionResult]:
        """Run all active detectors against one normalized log entry."""
        results: List[DetectionResult] = []
        for detector in self._active_detectors():
            try:
                detector_results = detector.detect_single(log_entry)
            except Exception as exc:  # noqa: BLE001 - one bad detector shouldn't block others
                logger.error(
                    "Detector '%s' raised an error on log_id=%s: %s",
                    detector.name,
                    log_entry.get("log_id"),
                    exc,
                    exc_info=True,
                )
                continue

            for result in detector_results:
                if not result.detector_name:
                    result.detector_name = detector.name
                if result.log_id is None:
                    result.log_id = log_entry.get("log_id")
                results.append(self._finalize(result))

        return results

    def run_batch(self, log_entries: List[Dict[str, Any]]) -> List[DetectionResult]:
        """Run all active detectors against a batch of normalized log entries."""
        results: List[DetectionResult] = []
        for detector in self._active_detectors():
            try:
                detector_results = detector.detect_batch(log_entries)
            except Exception as exc:  # noqa: BLE001
                logger.error(
                    "Detector '%s' raised an error during batch detection: %s",
                    detector.name,
                    exc,
                    exc_info=True,
                )
                continue

            for result in detector_results:
                if not result.detector_name:
                    result.detector_name = detector.name
                results.append(self._finalize(result))

        logger.info(
            "Detection batch complete: %d log entries, %d detector(s), %d result(s)",
            len(log_entries),
            len(self._active_detectors()),
            len(results),
        )
        return results