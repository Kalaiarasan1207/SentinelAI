"""Tests for the log normalizer service — field aliasing, timestamp
parsing, and severity normalization."""
import json

from app.services.log_normalizer_service import normalize_log_entry


def test_normalizes_common_field_aliases():
    raw = {
        "src_ip": "192.168.1.10",
        "dst_ip": "10.0.0.5",
        "user": "alice",
        "host": "webserver-01",
        "msg": "Failed login attempt",
    }
    result = normalize_log_entry(
        raw, upload_id="upload-123", source_file="test.csv", source_format="csv"
    )
    assert result["source_ip"] == "192.168.1.10"
    assert result["destination_ip"] == "10.0.0.5"
    assert result["username"] == "alice"
    assert result["hostname"] == "webserver-01"
    assert result["message"] == "Failed login attempt"


def test_generates_log_id_and_preserves_upload_metadata():
    raw = {"message": "test"}
    result = normalize_log_entry(
        raw, upload_id="upload-abc", source_file="firewall.json", source_format="json"
    )
    assert result["upload_id"] == "upload-abc"
    assert result["source_file"] == "firewall.json"
    assert result["source_format"] == "json"
    assert len(result["log_id"]) == 36  # UUID string length


def test_defaults_timestamp_when_missing():
    raw = {"message": "no timestamp here"}
    result = normalize_log_entry(
        raw, upload_id="u1", source_file="f.csv", source_format="csv"
    )
    assert result["timestamp"] is not None


def test_parses_various_timestamp_formats():
    raw = {"timestamp": "2026-07-11T10:30:00Z", "message": "test"}
    result = normalize_log_entry(raw, upload_id="u1", source_file="f.csv", source_format="csv")
    assert "2026-07-11" in result["timestamp"]


def test_normalizes_severity_synonyms():
    raw_warn = {"severity": "warn", "message": "test"}
    raw_crit = {"level": "3"}
    assert normalize_log_entry(raw_warn, upload_id="u", source_file="f", source_format="csv")["severity"] == "warning"
    assert normalize_log_entry(raw_crit, upload_id="u", source_file="f", source_format="csv")["severity"] == "error"


def test_preserves_original_data_in_raw_log():
    raw = {"unmapped_custom_field": "some_value", "message": "test"}
    result = normalize_log_entry(raw, upload_id="u", source_file="f", source_format="csv")
    raw_log_parsed = json.loads(result["raw_log"])
    assert raw_log_parsed["unmapped_custom_field"] == "some_value"


def test_missing_optional_fields_are_none_not_missing_key():
    raw = {"message": "minimal entry"}
    result = normalize_log_entry(raw, upload_id="u", source_file="f", source_format="csv")
    assert result["source_ip"] is None
    assert result["destination_ip"] is None
    assert result["username"] is None