"""Incident generation service.

The final step in the Sprint 3 detection pipeline: takes the
DetectionResults produced by the DetectionEngine (Module 1, populated by
Sigma rules from Module 2 and Isolation Forest from Module 4), runs each
one through the full RiskScoringEngine (Module 5) for context-aware
scoring, and persists the result as an Incident row in PostgreSQL.

Idempotent by design: generating incidents for the same DetectionResult
twice (e.g. a retried request) does not create duplicate incidents —
each detection_id maps to at most one incident.
"""
from typing import Any, Dict, List, Optional

from app.detection.detector_base import DetectionResult, DetectionSource
from app.detection.risk.risk_scoring_engine import RiskScoringEngine
from app.logging.logger import get_logger
from app.models.incident import Incident
from app.repositories.incident_repository import IncidentRepository

logger = get_logger(__name__)


def _derive_threat_type(detection: DetectionResult) -> str:
    """
    Derive a human-readable threat category from the detection's origin:
      - Sigma rules: use the first MITRE ATT&CK-style tag if present
        (e.g. "attack.credential_access" -> "credential_access"),
        falling back to a generic label if no tags exist.
      - Anomaly model: a fixed "anomalous_behavior" category, since
        Isolation Forest doesn't have a notion of attack technique —
        just "this looks statistically unusual".
    """
    if detection.source == DetectionSource.SIGMA_RULE:
        tags = detection.metadata.get("tags") or []
        for tag in tags:
            if isinstance(tag, str) and tag.startswith("attack."):
                return tag[len("attack."):]
        return "sigma_detection"
    return "anomalous_behavior"


def _build_evidence(detection: DetectionResult, log_entry: Dict[str, Any]) -> Dict[str, Any]:
    """Assemble the supporting evidence for an incident: what matched,
    plus the relevant identifying context from the log entry itself."""
    return {
        "matched_fields": detection.matched_fields,
        "log_context": {
            "log_id": log_entry.get("log_id"),
            "timestamp": log_entry.get("timestamp"),
            "source_ip": log_entry.get("source_ip"),
            "destination_ip": log_entry.get("destination_ip"),
            "username": log_entry.get("username"),
            "hostname": log_entry.get("hostname"),
            "event_type": log_entry.get("event_type"),
            "message": log_entry.get("message"),
        },
        "detector_metadata": detection.metadata,
    }


def _build_initial_timeline(detection: DetectionResult) -> List[Dict[str, Any]]:
    return [
        {
            "timestamp": detection.detected_at.isoformat(),
            "event": "detected",
            "description": f"Detected by {detection.detector_name or detection.source.value}",
        }
    ]


class IncidentGenerationService:
    def __init__(self, repository: IncidentRepository, risk_engine: RiskScoringEngine) -> None:
        self.repository = repository
        self.risk_engine = risk_engine

    def generate_incident(
        self, detection: DetectionResult, log_entry: Dict[str, Any]
    ) -> Optional[Incident]:
        """
        Create (or return the existing) Incident for one DetectionResult.
        Idempotent: calling this twice for the same detection_id returns
        the already-created incident rather than duplicating it.
        """
        existing = self.repository.get_by_detection_id(detection.detection_id)
        if existing is not None:
            logger.info(
                "Incident already exists for detection_id=%s (incident_id=%s); skipping duplicate",
                detection.detection_id,
                existing.id,
            )
            return existing

        risk_result = self.risk_engine.calculate(detection, log_entry)

        incident = Incident(
            title=detection.description or f"Detection by {detection.detector_name}",
            severity=risk_result.severity.value,
            status="detected",
            detection_source=detection.detector_name,
            detected_at=detection.detected_at,
            detection_id=detection.detection_id,
            threat_type=_derive_threat_type(detection),
            risk_score=risk_result.score,
            evidence=_build_evidence(detection, log_entry),
            timeline=_build_initial_timeline(detection),
        )

        created = self.repository.create(incident)
        logger.info(
            "Incident created: id=%s title=%r severity=%s risk_score=%s",
            created.id,
            created.title,
            created.severity,
            created.risk_score,
        )
        return created

    def generate_incidents(
        self, detections: List[DetectionResult], log_entries_by_id: Dict[str, Dict[str, Any]]
    ) -> List[Incident]:
        """
        Generate incidents for a batch of detections. Detections whose
        log_id has no corresponding entry in `log_entries_by_id` are
        skipped (with a warning) rather than failing the whole batch —
        this can happen if a log entry was deleted between detection and
        incident generation.
        """
        incidents: List[Incident] = []
        for detection in detections:
            log_entry = log_entries_by_id.get(detection.log_id or "")
            if log_entry is None:
                logger.warning(
                    "Skipping incident generation for detection_id=%s: no matching log entry "
                    "found for log_id=%s",
                    detection.detection_id,
                    detection.log_id,
                )
                continue

            incident = self.generate_incident(detection, log_entry)
            if incident is not None:
                incidents.append(incident)

        return incidents