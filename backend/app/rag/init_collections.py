"""Knowledge collection initialization — creates the four ChromaDB
collections if they don't already exist. Safe to run multiple times."""
from typing import Dict

from app.logging.logger import get_logger
from app.rag.chroma_client import get_chroma_client, get_embedding_function
from app.rag.collection_definitions import ALL_COLLECTION_TYPES, collection_name

logger = get_logger(__name__)


def initialize_collections() -> Dict[str, str]:
    """
    Ensure all four knowledge collections exist in ChromaDB, creating any
    that are missing. Returns a dict of {collection_name: "created" |
    "already_exists"}. Uses get_or_create_collection, which is naturally
    idempotent — no separate exists-check/race-condition handling needed,
    unlike OpenSearch's create-index API.
    """
    client = get_chroma_client()
    embedding_function = get_embedding_function()
    results: Dict[str, str] = {}

    for collection_type in ALL_COLLECTION_TYPES:
        name = collection_name(collection_type)
        existing_names = {c.name for c in client.list_collections()}
        already_existed = name in existing_names

        client.get_or_create_collection(name=name, embedding_function=embedding_function)

        results[name] = "already_exists" if already_existed else "created"
        logger.info(
            "ChromaDB collection %s: %s", name, "already existed" if already_existed else "created"
        )

    return results


if __name__ == "__main__":
    # Allows manual invocation: python -m app.rag.init_collections
    outcome = initialize_collections()
    for name, status in outcome.items():
        print(f"{name}: {status}")