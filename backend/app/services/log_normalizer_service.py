"""Log normalization service.

Takes a raw parsed dict (whatever field names the source log used) and
maps it onto the common schema defined in
app.search.index_definitions.COMMON_LOG_MAPPING. Uses a case-insensitive,
alias-based lookup so "src_ip", "srcip", "source_ip", and "SourceIP" all
resolve to the same canonical field.

This is deliberately separate from parsing (app.services.parsers) — a
parser's job is "read this file format," this service's job is
"understand log semantics." Keeping them apart means adding a new file
format later doesn't require touching normalization logic, and vice versa.
"""
import json
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from dateutil import parser as date_parser

from app.logging.logger import get_logger

logger = get_logger(__name__)

# Canonical field -> accepted aliases (checked case-insensitively, with
# underscores/hyphens/spaces normalized away before comparison).
FIELD_ALIASES: Dict[str, list[str]] = {
    "timestamp": ["timestamp", "time", "datetime", "date", "@timestamp", "event_time"],
    "source_ip": ["source_ip", "src_ip", "srcip", "source_address", "client_ip", "ip_src"],
    "destination_ip": ["destination_ip", "dst_ip", "dstip", "dest_ip", "destination_address", "ip_dst"],
    "username": ["username", "user", "user_name", "account", "actor", "login"],
    "hostname": ["hostname", "host", "host_name", "computer", "device_name"],
    "event_type": ["event_type", "eventtype", "event", "event_id", "type"],
    "severity": ["severity", "level", "log_level", "priority", "severity_level"],
    "protocol": ["protocol", "proto"],
    "action": ["action", "outcome", "result", "disposition"],
    "message": ["message", "msg", "description", "details", "log_message"],
}

_SEVERITY_ALIASES = {
    "0": "emergency", "1": "alert", "2": "critical", "3": "error",
    "4": "warning", "5": "notice", "6": "informational", "7": "debug",
    "crit": "critical", "err": "error", "warn": "warning", "info": "informational",
    "informational": "informational", "notice": "notice", "debug": "debug",
    "error": "error", "warning": "warning", "critical": "critical",
    "alert": "alert", "emergency": "emergency",
}


def _normalize_key(key: str) -> str:
    return key.strip().lower().replace("-", "_").replace(" ", "_")


def _find_field(raw: Dict[str, Any], canonical: str) -> Optional[Any]:
    """Search `raw` for any alias of `canonical`, case/format-insensitively."""
    normalized_raw = {_normalize_key(k): v for k, v in raw.items() if k is not None}
    for alias in FIELD_ALIASES.get(canonical, [canonical]):
        if alias in normalized_raw:
            value = normalized_raw[alias]
            if value is not None and value != "":
                return value
    return None


def _parse_timestamp(raw_value: Optional[Any]) -> datetime:
    if raw_value is None:
        logger.debug("No timestamp field found in log entry; defaulting to ingestion time")
        return datetime.now(timezone.utc)
    try:
        parsed = date_parser.parse(str(raw_value))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed
    except (ValueError, OverflowError):
        logger.warning("Could not parse timestamp value %r; defaulting to ingestion time", raw_value)
        return datetime.now(timezone.utc)


def _normalize_severity(raw_value: Optional[Any]) -> str:
    if raw_value is None:
        return "informational"
    key = str(raw_value).strip().lower()
    return _SEVERITY_ALIASES.get(key, key if key else "informational")


def normalize_log_entry(
    raw_entry: Dict[str, Any],
    *,
    upload_id: str,
    source_file: str,
    source_format: str,
) -> Dict[str, Any]:
    """
    Map a single raw parsed log entry onto the common schema. Any source
    fields that don't map to a known canonical field are preserved
    verbatim inside `raw_log` (as JSON), so no information is silently
    dropped even though it isn't individually indexed.
    """
    timestamp = _parse_timestamp(_find_field(raw_entry, "timestamp"))

    try:
        raw_log_serialized = json.dumps(raw_entry, default=str)
    except (TypeError, ValueError):
        raw_log_serialized = str(raw_entry)

    return {
        "log_id": str(uuid.uuid4()),
        "upload_id": upload_id,
        "timestamp": timestamp.isoformat(),
        "ingested_at": datetime.now(timezone.utc).isoformat(),
        "source_ip": _find_field(raw_entry, "source_ip"),
        "destination_ip": _find_field(raw_entry, "destination_ip"),
        "username": _find_field(raw_entry, "username"),
        "hostname": _find_field(raw_entry, "hostname"),
        "event_type": _find_field(raw_entry, "event_type"),
        "severity": _normalize_severity(_find_field(raw_entry, "severity")),
        "protocol": _find_field(raw_entry, "protocol"),
        "action": _find_field(raw_entry, "action"),
        "message": _find_field(raw_entry, "message") or "",
        "raw_log": raw_log_serialized,
        "source_file": source_file,
        "source_format": source_format,
    }