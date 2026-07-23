"""Integration tests for the ChromaDB client — run against a real
ChromaDB instance (the docker-compose 'chromadb' service), not mocks.

Skips gracefully if ChromaDB isn't reachable, mirroring how OpenSearch
integration tests behave when that service isn't up.
"""
import pytest

from app.rag.chroma_client import check_chromadb_health, get_chroma_client
from app.rag.collection_definitions import ALL_COLLECTION_TYPES, collection_name
from app.rag.init_collections import initialize_collections

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def chromadb_available():
    health = check_chromadb_health()
    if health["status"] != "connected":
        pytest.skip("ChromaDB not reachable; skipping ChromaDB integration tests")
    return True


def test_chromadb_health_check_reports_connected(chromadb_available):
    health = check_chromadb_health()
    assert health["status"] == "connected"


def test_initialize_collections_creates_all_four(chromadb_available):
    outcome = initialize_collections()
    assert len(outcome) == 4
    for collection_type in ALL_COLLECTION_TYPES:
        name = collection_name(collection_type)
        assert name in outcome
        assert outcome[name] in ("created", "already_exists")


def test_initialize_collections_is_idempotent(chromadb_available):
    first_run = initialize_collections()
    second_run = initialize_collections()

    # Whatever was created on the first run must show as already_exists
    # on the second — no duplicate collections, no errors on re-run.
    for name in first_run:
        assert second_run[name] == "already_exists"


def test_collections_are_actually_queryable(chromadb_available):
    initialize_collections()
    client = get_chroma_client()

    for collection_type in ALL_COLLECTION_TYPES:
        name = collection_name(collection_type)
        collection = client.get_collection(name=name)
        # A freshly created collection should be empty but queryable.
        assert collection.count() >= 0