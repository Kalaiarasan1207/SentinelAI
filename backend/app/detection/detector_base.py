"""Detector base interface and shared detection data contract.

Every concrete detector (Sigma rule matching in Module 2, Isolation
Forest anomaly detection in Module 4) implements `BaseDetector`. Keeping
this contract here — rather than duplicating a result shape in each
detector — means the engine, service, and REST layer can all work with
one consistent `DetectionResult`, regardless of which detector produced it.
"""
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional


class Severity(str, Enum):
    """Canonical severity levels used across the detection engine and,
    later, incidents. String-valued so it serializes cleanly in
    Pydantic/JSON without a separate mapping layer."""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFORMATIONAL = "informational"


class DetectionSource(str, Enum):
    """Which detector category produced a given DetectionResult. Used by
    downstream consumers (risk scoring, incident generation) to weigh or
    display detections differently by origin."""

    SIGMA_RULE = "sigma_rule"
    ANOMALY_MODEL = "anomaly_model"


@dataclass
class DetectionResult:
    """The output of any detector, for a single matched log entry.

    Fields are intentionally split into "always known at detection time"
    (source, log_id, matched_fields, description) versus "filled in by
    the calculators" (severity, confidence, risk_score) — detectors are
    not required to compute severity/confidence themselves; the
    DetectionEngine does that consistently via the calculator modules,
    unless a detector chooses to set them explicitly (e.g. a Sigma rule
    that declares its own `level`).
    """

    detection_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    source: DetectionSource = DetectionSource.SIGMA_RULE
    detector_name: str = ""
    log_id: Optional[str] = None
    matched_fields: Dict[str, Any] = field(default_factory=dict)
    description: str = ""
    rule_id: Optional[str] = None
    rule_level: Optional[str] = None
    anomaly_score: Optional[float] = None
    severity: Optional[Severity] = None
    confidence: Optional[float] = None
    risk_score: Optional[int] = None
    detected_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    metadata: Dict[str, Any] = field(default_factory=dict)


class BaseDetector(ABC):
    """Strategy interface implemented by every concrete detector.

    Two entry points exist because detectors fall into two shapes:
      - Per-log detectors (e.g. Sigma rules) only ever need to look at
        one normalized log entry at a time -> implement `detect_single`.
      - Batch/statistical detectors (e.g. Isolation Forest) need the
        whole set of log entries at once to compute features and score
        relative to the batch -> override `detect_batch` directly.

    The default `detect_batch` implementation simply calls
    `detect_single` for every entry, so per-log detectors never need to
    think about batching at all.
    """

    #: Human-readable name, used in DetectionResult.detector_name and logs.
    name: str = "base_detector"

    #: Whether this detector is currently active. The DetectionEngine
    #: skips disabled detectors entirely rather than calling detect_*
    #: and discarding results, so disabling a detector has zero runtime cost.
    enabled: bool = True

    @abstractmethod
    def detect_single(self, log_entry: Dict[str, Any]) -> List[DetectionResult]:
        """Evaluate a single normalized log entry, returning zero or more
        DetectionResults (a single log entry can trigger multiple rules)."""
        raise NotImplementedError

    def detect_batch(self, log_entries: List[Dict[str, Any]]) -> List[DetectionResult]:
        """Evaluate a batch of normalized log entries. Default
        implementation delegates to `detect_single` per entry; override
        this for detectors that need whole-batch context (e.g. computing
        statistical features across all entries before scoring any one
        of them).

        Note for overriders: this default implementation attaches
        `log_id` from each source entry onto its resulting
        DetectionResult(s) automatically. If you override `detect_batch`
        directly (as a whole-batch statistical detector will), you are
        responsible for setting `result.log_id` yourself on each
        DetectionResult you produce, since the engine has no way to
        infer which of the many input entries a given result came from
        once they've been merged into one batch."""
        results: List[DetectionResult] = []
        for entry in log_entries:
            for result in self.detect_single(entry):
                if result.log_id is None:
                    result.log_id = entry.get("log_id")
                results.append(result)
        return results