"""Severity calculation.

Normalizes whatever a detector natively knows (a Sigma rule's declared
`level` string, or an anomaly detector's confidence score) into the
canonical `Severity` enum used everywhere downstream. Kept separate from
`risk_scoring` deliberately: severity here is a per-detection,
detector-local judgment ("how bad does this look in isolation?"), while
risk scoring (Module 5) combines severity with broader context — event
frequency, asset importance, historical behavior — to produce a final
incident-level 0-100 score.
"""
from typing import Optional

from app.detection.detector_base import Severity

_RULE_LEVEL_MAP = {
    "critical": Severity.CRITICAL,
    "high": Severity.HIGH,
    "medium": Severity.MEDIUM,
    "low": Severity.LOW,
    "informational": Severity.INFORMATIONAL,
    "info": Severity.INFORMATIONAL,
}


def severity_from_rule_level(rule_level: Optional[str]) -> Severity:
    """Map a Sigma-style rule level string onto the canonical Severity enum.
    Unrecognized or missing levels default to MEDIUM rather than silently
    guessing HIGH/LOW, so unexpected rule metadata doesn't skew triage."""
    if not rule_level:
        return Severity.MEDIUM
    return _RULE_LEVEL_MAP.get(rule_level.strip().lower(), Severity.MEDIUM)


def severity_from_confidence(confidence: float) -> Severity:
    """
    Derive a severity level from a bare confidence score (0.0-1.0), for
    detectors that have no native notion of severity — e.g. an anomaly
    detector only knows "how anomalous", not "how dangerous".

    Thresholds are intentionally conservative (biased toward MEDIUM/LOW
    rather than over-alerting CRITICAL) since anomaly-only signals lack
    the human-curated context a Sigma rule author provides.
    """
    if confidence >= 0.9:
        return Severity.CRITICAL
    if confidence >= 0.75:
        return Severity.HIGH
    if confidence >= 0.5:
        return Severity.MEDIUM
    if confidence >= 0.25:
        return Severity.LOW
    return Severity.INFORMATIONAL


# Ordering used for comparisons/sorting (e.g. "show most severe first").
SEVERITY_ORDER = [
    Severity.CRITICAL,
    Severity.HIGH,
    Severity.MEDIUM,
    Severity.LOW,
    Severity.INFORMATIONAL,
]


def severity_rank(severity: Severity) -> int:
    """Lower rank = more severe. Useful as a sort key."""
    try:
        return SEVERITY_ORDER.index(severity)
    except ValueError:
        return len(SEVERITY_ORDER)