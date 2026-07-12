"""Log search service — read/search/delete/aggregate operations against
the normalized log content stored in OpenSearch. Kept separate from
LogUploadService (which only writes/ingests) so read-heavy query logic
doesn't get tangled with the upload pipeline.
"""
from typing import Any, Dict, List, Optional, Tuple

from opensearchpy.exceptions import NotFoundError as OpenSearchNotFoundError

from app.config.settings import get_settings
from app.logging.logger import get_logger
from app.search.index_definitions import ALL_INDEX_TYPES, LogIndexType, index_name
from app.search.opensearch_client import get_opensearch_client

settings = get_settings()
logger = get_logger(__name__)


def _resolve_target_index(index_type: Optional[str]) -> str:
    """Return either a single concrete index name, or a wildcard pattern
    covering all four log indices."""
    if index_type:
        try:
            return index_name(LogIndexType(index_type))
        except ValueError:
            # Invalid index_type is treated as "search everything" rather
            # than raising here — validation belongs to the API layer.
            pass
    return f"{settings.OPENSEARCH_INDEX_PREFIX}-*"


def _hit_to_entry(hit: Dict[str, Any]) -> Dict[str, Any]:
    source = hit.get("_source", {})
    return {**source, "index": hit.get("_index")}


class LogSearchService:
    def __init__(self) -> None:
        self.client = get_opensearch_client()

    def search_logs(
        self,
        *,
        query: Optional[str] = None,
        index_type: Optional[str] = None,
        severity: Optional[str] = None,
        source_ip: Optional[str] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> Tuple[int, List[Dict[str, Any]]]:
        target_index = _resolve_target_index(index_type)

        must_clauses: List[Dict[str, Any]] = []
        filter_clauses: List[Dict[str, Any]] = []

        if query:
            must_clauses.append(
                {
                    "bool": {
                        "should": [
                            {
                                "simple_query_string": {
                                    "query": query,
                                    "fields": ["message"],
                                    "default_operator": "and",
                                    "lenient": True,
                                }
                            },
                            {"wildcard": {"username": {"value": f"*{query}*", "case_insensitive": True}}},
                            {"wildcard": {"hostname": {"value": f"*{query}*", "case_insensitive": True}}},
                            {"wildcard": {"event_type": {"value": f"*{query}*", "case_insensitive": True}}},
                            {"wildcard": {"action": {"value": f"*{query}*", "case_insensitive": True}}},
                        ],
                        "minimum_should_match": 1,
                    }
                }
            )
        if severity:
            filter_clauses.append({"term": {"severity": severity.lower()}})
        if source_ip:
            filter_clauses.append({"term": {"source_ip": source_ip}})

        body: Dict[str, Any] = {
            "query": {
                "bool": {
                    "must": must_clauses or [{"match_all": {}}],
                    "filter": filter_clauses,
                }
            },
            "sort": [{"timestamp": {"order": "desc"}}],
            "from": (page - 1) * page_size,
            "size": page_size,
        }

        try:
            response = self.client.search(index=target_index, body=body)
        except OpenSearchNotFoundError:
            return 0, []

        total = response["hits"]["total"]["value"]
        entries = [_hit_to_entry(hit) for hit in response["hits"]["hits"]]
        return total, entries

    def get_log_by_id(self, log_id: str, index_type: Optional[str] = None) -> Optional[Dict[str, Any]]:
        if index_type:
            target_index = index_name(LogIndexType(index_type))
            try:
                result = self.client.get(index=target_index, id=log_id)
                return {**result["_source"], "index": result["_index"]}
            except OpenSearchNotFoundError:
                return None

        # No index_type given — search across all indices by log_id field.
        body = {"query": {"term": {"log_id": log_id}}, "size": 1}
        response = self.client.search(
            index=f"{settings.OPENSEARCH_INDEX_PREFIX}-*", body=body
        )
        hits = response["hits"]["hits"]
        if not hits:
            return None
        return _hit_to_entry(hits[0])

    def delete_log(self, log_id: str, index_type: Optional[str] = None) -> bool:
        if index_type:
            target_index = index_name(LogIndexType(index_type))
            try:
                self.client.delete(index=target_index, id=log_id)
                return True
            except OpenSearchNotFoundError:
                return False

        # Find which concrete index actually holds this document first.
        entry = self.get_log_by_id(log_id, index_type=None)
        if entry is None:
            return False
        try:
            self.client.delete(index=entry["index"], id=log_id)
            return True
        except OpenSearchNotFoundError:
            return False

    def get_statistics(self, index_type: Optional[str] = None) -> Dict[str, Any]:
        target_index = _resolve_target_index(index_type)

        body = {
            "size": 0,
            "aggs": {
                "by_severity": {"terms": {"field": "severity", "size": 20}},
                "by_day": {
                    "date_histogram": {
                        "field": "timestamp",
                        "calendar_interval": "day",
                        "format": "yyyy-MM-dd",
                    }
                },
            },
        }

        try:
            response = self.client.search(index=target_index, body=body)
        except OpenSearchNotFoundError:
            return {"total_logs": 0, "by_severity": [], "by_day": [], "index_type": index_type}

        total = response["hits"]["total"]["value"]
        by_severity = [
            {"severity": bucket["key"], "count": bucket["doc_count"]}
            for bucket in response["aggregations"]["by_severity"]["buckets"]
        ]
        by_day = [
            {"date": bucket["key_as_string"], "count": bucket["doc_count"]}
            for bucket in response["aggregations"]["by_day"]["buckets"]
        ]

        return {
            "total_logs": total,
            "by_severity": by_severity,
            "by_day": by_day,
            "index_type": index_type,
        }