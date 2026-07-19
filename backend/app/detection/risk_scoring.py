"""Risk scoring — base (per-detection) implementation.

Module 1 scope: combine a single detection's severity and confidence
into a preliminary 0-100 risk score. This answers "how risky does this
one detection look, on its own?"

Module 5 (the full Risk Scoring Engine) builds on top of this base score
rather than replacing it — it will layer in event frequency, asset
importance, and historical behavior to produce the final incident-level
score. Keeping this separation means Module 1's detectors always have a
meaningful, immediately-usable risk_score, even before Module 5 exists.
"""
from app.detection.detector_base import Severity

_SEVERITY_BASE_SCORE = {
    Severity.CRITICAL: 90,
    Severity.HIGH: 70,
    Severity.MEDIUM: 50,
    Severity.LOW: 25,
    Severity.INFORMATIONAL: 10,
}

_SEVERITY_SCORE_RANGE = {
    # How much headroom confidence can add on top of the base score
    # before hitting the next severity band, keeping scores monotonic
    # with severity (a HIGH detection never outscores a CRITICAL one).
    Severity.CRITICAL: 10,
    Severity.HIGH: 19,
    Severity.MEDIUM: 19,
    Severity.LOW: 24,
    Severity.INFORMATIONAL: 9,
}


def calculate_base_risk_score(severity: Severity, confidence: float) -> int:
    """
    Combine severity and confidence into a single 0-100 integer score for
    one detection. Confidence acts as a fine-grained adjustment within
    the severity's score band, not an independent axis — a
    low-confidence CRITICAL detection still outranks a high-confidence
    LOW one, since severity reflects potential impact and confidence
    only reflects certainty about that impact being real.
    """
    confidence = max(0.0, min(confidence, 1.0))
    base = _SEVERITY_BASE_SCORE[severity]
    headroom = _SEVERITY_SCORE_RANGE[severity]
    score = base + round(confidence * headroom)
    return max(0, min(score, 100))