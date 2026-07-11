"""OpenSearch index definitions.

Defines the four log indices and their shared mapping (the common
normalized log schema). Using an explicit mapping — rather than letting
OpenSearch dynamically infer field types — keeps search/filter queries
predictable, per Sprint 0's Section 19 design.
"""
from enum import Enum
from typing import Any, Dict

from app.config.settings import get_settings

settings = get_settings()


class LogIndexType(str, Enum):
    SYSTEM = "system_logs"
    SECURITY = "security_logs"
    APPLICATION = "application_logs"
    NETWORK = "network_logs"


def index_name(index_type: LogIndexType) -> str:
    """Build the fully-qualified index name, e.g. 'sentinelai-security_logs'."""
    return f"{settings.OPENSEARCH_INDEX_PREFIX}-{index_type.value}"


ALL_INDEX_TYPES = [
    LogIndexType.SYSTEM,
    LogIndexType.SECURITY,
    LogIndexType.APPLICATION,
    LogIndexType.NETWORK,
]


# Common normalized log schema shared by every index. Every uploaded log
# entry (regardless of source format) is normalized into this shape before
# being indexed — see app.services.log_normalizer_service.
COMMON_LOG_MAPPING: Dict[str, Any] = {
    "settings": {
        "number_of_shards": 1,
        "number_of_replicas": 0,
    },
    "mappings": {
        "properties": {
            "log_id": {"type": "keyword"},
            "upload_id": {"type": "keyword"},
            "timestamp": {"type": "date"},
            "ingested_at": {"type": "date"},
            "source_ip": {"type": "ip", "ignore_malformed": True},
            "destination_ip": {"type": "ip", "ignore_malformed": True},
            "username": {"type": "keyword"},
            "hostname": {"type": "keyword"},
            "event_type": {"type": "keyword"},
            "severity": {"type": "keyword"},
            "protocol": {"type": "keyword"},
            "action": {"type": "keyword"},
            "message": {"type": "text"},
            "raw_log": {"type": "text", "index": False},
            "source_file": {"type": "keyword"},
            "source_format": {"type": "keyword"},
        }
    },
}


def get_index_definition(index_type: LogIndexType) -> Dict[str, Any]:
    """All four indices currently share the same mapping; kept as a
    function (rather than a flat dict) so future sprints can diverge
    per-index without changing callers."""
    return COMMON_LOG_MAPPING