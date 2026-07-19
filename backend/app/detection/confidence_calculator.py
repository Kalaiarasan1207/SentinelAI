"""Confidence calculation.

Confidence answers "how sure are we this detection is real, not noise?"
— distinct from severity ("how bad would it be if real?") and risk score
("how urgent is this, all things considered?"). Kept as pure functions
(no state, no I/O) so they're trivially unit-testable and reusable by
any detector without coupling to a specific detector implementation.
"""
from typing import Optional


def calculate_rule_based_confidence(
    matched_field_count: int,
    total_condition_count: int,
    rule_level: Optional[str] = None,
) -> float:
    """
    Confidence for a rule/signature-based detection (e.g. Sigma), derived
    from how much of the rule's condition actually matched and how
    specific the rule's declared severity level is.

    A rule that fully matches all its conditions is more trustworthy than
    a partial/fuzzy match; a rule explicitly marked "critical"/"high" by
    its author also carries more inherent confidence than an
    "informational" one, since rule authors calibrate severity based on
    how indicative the pattern is of real malicious activity.
    """
    if total_condition_count <= 0:
        return 0.0

    match_ratio = min(matched_field_count / total_condition_count, 1.0)

    level_weight = {
        "critical": 1.0,
        "high": 0.9,
        "medium": 0.75,
        "low": 0.6,
        "informational": 0.4,
    }.get((rule_level or "").lower(), 0.75)

    confidence = match_ratio * level_weight
    return round(min(max(confidence, 0.0), 1.0), 4)


def calculate_anomaly_confidence(anomaly_score: float, threshold: float) -> float:
    """
    Confidence for a statistical/anomaly-based detection (e.g. Isolation
    Forest), derived from how far the anomaly score sits beyond the
    decision threshold. Isolation Forest scores are typically negative
    for anomalies and positive for normal points (scikit-learn
    convention) — the further below the threshold, the more confidently
    anomalous the point is.

    A linear scaling is used, capped at 1.0, so scores far past the
    threshold don't produce runaway confidence values.
    """
    if threshold == 0:
        distance = abs(anomaly_score)
    else:
        distance = (threshold - anomaly_score) / abs(threshold)

    confidence = max(0.0, min(distance, 1.0))
    return round(confidence, 4)