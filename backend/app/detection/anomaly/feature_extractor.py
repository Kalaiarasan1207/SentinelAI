"""Feature extraction for anomaly detection.

Turns a normalized log entry (the same dict shape produced by
app.services.log_normalizer_service) into a fixed-length numeric feature
vector Isolation Forest can consume. Kept as pure functions with no
model/sklearn dependency, so feature logic can be unit-tested and
reasoned about independently of the model itself.

Feature choice rationale: these are intentionally simple, generic
signals available on *any* log regardless of source system (unlike
Sigma rules, which can reference source-specific fields) — Isolation
Forest's job is to catch "this looks statistically unusual" patterns
that a human wouldn't have written a specific rule for.
"""
from datetime import datetime
from typing import Any, Dict, List

from dateutil import parser as date_parser

FEATURE_NAMES: List[str] = [
    "hour_of_day",
    "day_of_week",
    "is_weekend",
    "message_length",
    "raw_log_length",
    "has_source_ip",
    "has_destination_ip",
    "severity_score",
    "username_length",
    "action_length",
]

_SEVERITY_SCORES = {
    "emergency": 7,
    "alert": 6,
    "critical": 6,
    "error": 5,
    "warning": 4,
    "notice": 3,
    "informational": 1,
    "debug": 0,
}


def _parse_timestamp(raw_value: Any) -> datetime:
    if raw_value is None:
        return datetime.now()
    try:
        return date_parser.parse(str(raw_value))
    except (ValueError, OverflowError):
        return datetime.now()


def extract_features(log_entry: Dict[str, Any]) -> List[float]:
    """Extract a fixed-length numeric feature vector from one normalized
    log entry. Always returns a list matching FEATURE_NAMES in order and
    length, regardless of which fields are present/missing on the entry
    (missing fields contribute a neutral/zero value rather than raising)."""
    timestamp = _parse_timestamp(log_entry.get("timestamp"))

    message = log_entry.get("message") or ""
    raw_log = log_entry.get("raw_log") or ""
    username = log_entry.get("username") or ""
    action = log_entry.get("action") or ""
    severity = str(log_entry.get("severity") or "informational").lower()

    day_of_week = timestamp.weekday()  # 0=Monday .. 6=Sunday

    return [
        float(timestamp.hour),
        float(day_of_week),
        1.0 if day_of_week >= 5 else 0.0,
        float(len(str(message))),
        float(len(str(raw_log))),
        1.0 if log_entry.get("source_ip") else 0.0,
        1.0 if log_entry.get("destination_ip") else 0.0,
        float(_SEVERITY_SCORES.get(severity, 1)),
        float(len(str(username))),
        float(len(str(action))),
    ]


def extract_batch(log_entries: List[Dict[str, Any]]) -> List[List[float]]:
    """Extract feature vectors for a batch of log entries, preserving order."""
    return [extract_features(entry) for entry in log_entries]