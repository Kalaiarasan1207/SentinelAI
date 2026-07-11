"""Index initialization — creates the four log indices if they don't
already exist. Safe to run multiple times (idempotent)."""
from opensearchpy.exceptions import RequestError

from app.logging.logger import get_logger
from app.search.index_definitions import ALL_INDEX_TYPES, get_index_definition, index_name
from app.search.opensearch_client import get_opensearch_client

logger = get_logger(__name__)


def initialize_indices() -> dict[str, str]:
    """
    Ensure all required OpenSearch indices exist, creating any that are
    missing. Returns a dict of {index_name: "created" | "already_exists"}.
    """
    client = get_opensearch_client()
    results: dict[str, str] = {}

    for index_type in ALL_INDEX_TYPES:
        name = index_name(index_type)
        if client.indices.exists(index=name):
            results[name] = "already_exists"
            logger.info("OpenSearch index already exists: %s", name)
            continue

        try:
            client.indices.create(index=name, body=get_index_definition(index_type))
            results[name] = "created"
            logger.info("OpenSearch index created: %s", name)
        except RequestError as exc:
            # Race condition guard: another process created it between the
            # exists() check and create() call.
            if "resource_already_exists_exception" in str(exc):
                results[name] = "already_exists"
                logger.info("OpenSearch index created concurrently: %s", name)
            else:
                logger.error("Failed to create OpenSearch index %s: %s", name, exc)
                raise

    return results


if __name__ == "__main__":
    # Allows manual invocation: python -m app.search.init_indices
    outcome = initialize_indices()
    for idx, status in outcome.items():
        print(f"{idx}: {status}")