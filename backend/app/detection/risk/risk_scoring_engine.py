"""Risk scoring engine — the full, configurable scoring layer.

Builds on top of Module 1's `calculate_base_risk_score` (severity +
confidence only) by layering in three additional factors:
  - Event frequency: is this same rule/entity combination firing
    repeatedly right now?
  - Asset importance: is the affected host something that matters more
    (a domain controller) or less (a disposable test VM)?
  - Historical behavior: has this entity (user/IP) been involved in
    prior detections before, ever?

This module doesn't replace or modify Module 1's DetectionEngine — it's
a separate, standalone engine that Module 6 (Incident Generation) will
call for each detection when constructing an incident, giving incidents
a more complete risk assessment than a single detection's severity and
confidence alone can provide.
"""
from dataclasses import dataclass
from typing import Any, Dict, Optional

from app.detection.detector_base import DetectionResult, Severity
from app.detection.risk.asset_importance import AssetImportanceRegistry
from app.detection.risk.event_frequency_tracker import EventFrequencyTracker
from app.detection.risk.historical_behavior_tracker import HistoricalBehaviorTracker
from app.detection.risk_scoring import calculate_base_risk_score

#: Points added per repeat occurrence within the frequency window,
#: capped so a single noisy rule can't alone push a score to 100.
FREQUENCY_POINTS_PER_OCCURRENCE = 3
FREQUENCY_MAX_BONUS = 15

#: Points added per prior historical occurrence for the same entity,
#: similarly capped.
HISTORICAL_POINTS_PER_OCCURRENCE = 2
HISTORICAL_MAX_BONUS = 10

#: Score -> Severity thresholds for the *final*, fully-combined score.
#: Deliberately separate from Module 1's confidence-only
#: severity_from_confidence(), since the combined score can diverge
#: meaningfully from the base detection's own severity (e.g. a MEDIUM
#: detection against a critical asset with a long repeat history should
#: be able to surface as HIGH overall).
_SCORE_SEVERITY_THRESHOLDS = (
    (90, Severity.CRITICAL),
    (70, Severity.HIGH),
    (50, Severity.MEDIUM),
    (25, Severity.LOW),
    (0, Severity.INFORMATIONAL),
)


def severity_from_score(score: int) -> Severity:
    """Map a final 0-100 combined risk score onto the canonical Severity enum."""
    for threshold, severity in _SCORE_SEVERITY_THRESHOLDS:
        if score >= threshold:
            return severity
    return Severity.INFORMATIONAL


@dataclass
class RiskScoreResult:
    """Full breakdown of a risk score calculation — not just the final
    number, so callers (e.g. an incident detail view) can show *why* a
    score is what it is, not just the number itself."""

    score: int
    severity: Severity
    base_score: int
    frequency_count: int
    frequency_bonus: int
    asset_importance: str
    asset_bonus: int
    historical_count: int
    historical_bonus: int


class RiskScoringEngine:
    def __init__(
        self,
        asset_registry: AssetImportanceRegistry,
        frequency_tracker: Optional[EventFrequencyTracker] = None,
        historical_tracker: Optional[HistoricalBehaviorTracker] = None,
    ) -> None:
        self.asset_registry = asset_registry
        self.frequency_tracker = frequency_tracker or EventFrequencyTracker()
        self.historical_tracker = historical_tracker or HistoricalBehaviorTracker()

    @staticmethod
    def _entity_key(log_entry: Dict[str, Any]) -> Optional[str]:
        """The 'who/what is behind this' key used for both frequency and
        historical tracking — prefers username, falls back to source IP,
        since not every log has a username but most have an IP."""
        return log_entry.get("username") or log_entry.get("source_ip")

    def _frequency_key(self, detection: DetectionResult, log_entry: Dict[str, Any]) -> str:
        rule_component = detection.rule_id or detection.detector_name or "unknown_detector"
        entity_component = self._entity_key(log_entry) or "unknown_entity"
        return f"{rule_component}:{entity_component}"

    def calculate(self, detection: DetectionResult, log_entry: Dict[str, Any]) -> RiskScoreResult:
        """
        Calculate the full, combined risk score and severity for one
        detection in the context of the log entry that triggered it.
        Each call records one occurrence in both the frequency and
        historical trackers — callers should call this exactly once per
        detection, not speculatively/repeatedly, since it has tracking
        side effects by design (that's how frequency/history accumulate).
        """
        severity = detection.severity or Severity.MEDIUM
        confidence = detection.confidence if detection.confidence is not None else 0.5
        base_score = calculate_base_risk_score(severity, confidence)

        frequency_key = self._frequency_key(detection, log_entry)
        frequency_count = self.frequency_tracker.record_and_count(frequency_key)
        frequency_bonus = max(0, min((frequency_count - 1) * FREQUENCY_POINTS_PER_OCCURRENCE, FREQUENCY_MAX_BONUS))

        hostname = log_entry.get("hostname")
        asset_importance = self.asset_registry.get_importance(hostname)
        asset_bonus = self.asset_registry.get_importance_weight(hostname)

        entity_key = self._entity_key(log_entry)
        historical_count = self.historical_tracker.record_and_count(entity_key)
        historical_bonus = max(
            0, min((historical_count - 1) * HISTORICAL_POINTS_PER_OCCURRENCE, HISTORICAL_MAX_BONUS)
        )

        final_score = base_score + frequency_bonus + asset_bonus + historical_bonus
        final_score = max(0, min(final_score, 100))
        final_severity = severity_from_score(final_score)

        return RiskScoreResult(
            score=final_score,
            severity=final_severity,
            base_score=base_score,
            frequency_count=frequency_count,
            frequency_bonus=frequency_bonus,
            asset_importance=asset_importance,
            asset_bonus=asset_bonus,
            historical_count=historical_count,
            historical_bonus=historical_bonus,
        )