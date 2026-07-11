"""Unit tests for OpenSearch index definitions.

These tests only exercise pure functions (index naming, mapping shape) and
do not require a live OpenSearch instance — that's covered by the
integration tests added in a later Sprint 2 module (Testing).
"""
from app.search.index_definitions import ALL_INDEX_TYPES, LogIndexType, get_index_definition, index_name


def test_all_index_types_have_unique_names():
    names = [index_name(t) for t in ALL_INDEX_TYPES]
    assert len(names) == len(set(names))


def test_index_name_uses_configured_prefix():
    name = index_name(LogIndexType.SECURITY)
    assert name.endswith("security_logs")
    assert "-" in name


def test_index_definition_has_expected_common_fields():
    definition = get_index_definition(LogIndexType.SYSTEM)
    properties = definition["mappings"]["properties"]
    for field in ["log_id", "timestamp", "source_ip", "severity", "message", "raw_log"]:
        assert field in properties