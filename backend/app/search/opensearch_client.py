"""OpenSearch client — connection management and health check.

A single, process-wide OpenSearch client is created lazily on first use
(mirrors the SQLAlchemy `engine` pattern in app.database.session) and
reused across requests. Kept in its own module so it can be imported by
both the index-initialization script and the FastAPI dependency layer
without circular imports.
"""
from functools import lru_cache
from typing import Any, Dict, List, Tuple

from opensearchpy import OpenSearch
from opensearchpy.exceptions import OpenSearchException
from opensearchpy.helpers import bulk

from app.config.settings import get_settings
from app.logging.logger import get_logger

settings = get_settings()
logger = get_logger(__name__)


@lru_cache
def get_opensearch_client() -> OpenSearch:
    """Return a cached, process-wide OpenSearch client instance."""
    auth = None
    if settings.OPENSEARCH_USERNAME and settings.OPENSEARCH_PASSWORD:
        auth = (settings.OPENSEARCH_USERNAME, settings.OPENSEARCH_PASSWORD)

    client = OpenSearch(
        hosts=[{"host": settings.OPENSEARCH_HOST, "port": settings.OPENSEARCH_PORT}],
        http_auth=auth,
        use_ssl=settings.OPENSEARCH_USE_SSL,
        verify_certs=settings.OPENSEARCH_VERIFY_CERTS,
        ssl_show_warn=False,
        scheme=settings.OPENSEARCH_SCHEME,
        timeout=settings.OPENSEARCH_REQUEST_TIMEOUT,
        max_retries=2,
        retry_on_timeout=True,
    )
    logger.info(
        "OpenSearch client initialized for %s:%s", settings.OPENSEARCH_HOST, settings.OPENSEARCH_PORT
    )
    return client


def check_opensearch_health() -> Dict[str, Any]:
    """
    Return a small health summary for OpenSearch. Never raises — callers
    (e.g. the /health endpoint) should be able to report "unavailable"
    rather than crash if OpenSearch is down.
    """
    try:
        client = get_opensearch_client()
        info = client.info()
        cluster_health = client.cluster.health()
        return {
            "status": "connected",
            "cluster_status": cluster_health.get("status", "unknown"),
            "version": info.get("version", {}).get("number", "unknown"),
        }
    except OpenSearchException as exc:
        logger.warning("OpenSearch health check failed: %s", exc)
        return {"status": "unavailable", "cluster_status": None, "version": None}
    except Exception as exc:  # noqa: BLE001 - health check must never raise
        logger.warning("Unexpected error during OpenSearch health check: %s", exc)
        return {"status": "unavailable", "cluster_status": None, "version": None}


def bulk_index_documents(
    index_name: str, documents: List[Dict[str, Any]]
) -> Tuple[int, List[Dict[str, Any]]]:
    """
    Bulk-index a list of already-normalized documents into the given
    index. Returns (success_count, list_of_errors). Never raises for
    per-document failures — those are captured in the errors list so the
    caller can record partial success (e.g. "48 of 50 rows indexed").

    Raises OpenSearchException only for connection-level failures (the
    whole cluster being unreachable), which the caller should treat as a
    fatal upload failure rather than a per-row issue.
    """
    if not documents:
        return 0, []

    client = get_opensearch_client()
    actions = [
        {"_index": index_name, "_id": doc.get("log_id"), "_source": doc} for doc in documents
    ]

    success_count, errors = bulk(
        client,
        actions,
        raise_on_error=False,
        raise_on_exception=False,
        stats_only=False,
    )
    return success_count, errors