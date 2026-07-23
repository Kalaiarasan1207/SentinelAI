"""ChromaDB client — connection management, health check, and the shared
embedding function used across all knowledge collections.

Mirrors app.search.opensearch_client's pattern: a lazily-created,
process-wide client cached via lru_cache, plus a health check that never
raises (so /health-style endpoints can report "unavailable" instead of
crashing). Embeddings use ChromaDB's local SentenceTransformer-based
embedding function (all-MiniLM-L6-v2 by default) — this runs entirely on
CPU, requires no API key, and downloads its small model file once on
first use, keeping the whole knowledge base 100% local per the project's
zero-paid-API constraint.
"""
from functools import lru_cache
from typing import Any, Dict

import chromadb
from chromadb.utils import embedding_functions

from app.config.settings import get_settings
from app.logging.logger import get_logger

settings = get_settings()
logger = get_logger(__name__)


@lru_cache
def get_chroma_client() -> chromadb.ClientAPI:
    """Return a cached, process-wide ChromaDB HTTP client instance,
    pointed at the ChromaDB container defined in docker-compose.yml."""
    logger.info(
        "Attempting ChromaDB connection to host=%r port=%r (resolved from settings)",
        settings.CHROMADB_HOST,
        settings.CHROMADB_PORT,
    )
    client = chromadb.HttpClient(host=settings.CHROMADB_HOST, port=int(settings.CHROMADB_PORT))
    logger.info(
        "ChromaDB client initialized for %s:%s", settings.CHROMADB_HOST, settings.CHROMADB_PORT
    )
    return client


@lru_cache
def get_embedding_function():
    """Return the shared local embedding function used by every knowledge
    collection. Cached so the underlying model is loaded into memory once,
    not once per collection."""
    return embedding_functions.SentenceTransformerEmbeddingFunction(
        model_name=settings.CHROMADB_EMBEDDING_MODEL
    )


def check_chromadb_health() -> Dict[str, Any]:
    """
    Return a small health summary for ChromaDB. Never raises — callers
    (e.g. the /health endpoint) should be able to report "unavailable"
    rather than crash if ChromaDB is down.
    """
    try:
        client = get_chroma_client()
        heartbeat = client.heartbeat()
        return {"status": "connected", "heartbeat_ns": heartbeat}
    except Exception as exc:  # noqa: BLE001 - health check must never raise
        logger.warning("ChromaDB health check failed: %s", exc)
        return {"status": "unavailable", "heartbeat_ns": None}