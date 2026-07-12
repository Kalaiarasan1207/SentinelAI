"""End-to-end integration test: real PostgreSQL + real OpenSearch, no
mocks anywhere. This is the test that would have caught the keyword-field
search bug found during manual testing — mocked unit tests can't catch
issues in how we actually query OpenSearch, only a real cluster can.

Skips gracefully if either dependency isn't reachable, so this doesn't
break CI/local runs when Docker services aren't up.
"""
import time
import uuid

import pytest

from app.repositories.log_upload_repository import LogUploadRepository
from app.services.log_search_service import LogSearchService
from app.services.log_upload_service import LogUploadService

pytestmark = pytest.mark.integration


@pytest.fixture()
def upload_service(db_session):
    return LogUploadService(LogUploadRepository(db_session))


@pytest.fixture()
def search_service():
    return LogSearchService()


def test_full_pipeline_upload_then_search_and_retrieve(
    db_session, opensearch_available, upload_service, search_service
):
    if not opensearch_available:
        pytest.skip("OpenSearch not reachable; skipping full-pipeline integration test")

    # Use a unique marker string so this test's rows don't collide with
    # any other data already sitting in the shared dev OpenSearch indices.
    marker = f"itest-{uuid.uuid4().hex[:8]}"
    csv_content = (
        f"user,action,message\n"
        f"{marker}-alice,login,{marker} successful login\n"
        f"{marker}-bob,logout,{marker} user logged out\n"
    ).encode("utf-8")

    upload = upload_service.process_upload(
        filename=f"{marker}.csv",
        file_bytes=csv_content,
        index_type="security_logs",
    )

    assert upload.status == "completed"
    assert upload.total_records == 2
    assert upload.indexed_records == 2

    # OpenSearch indexing is near-real-time but not always instant;
    # a short, bounded wait avoids flakiness without hardcoding a long sleep.
    time.sleep(1)

    total, results = search_service.search_logs(query=marker, index_type="security_logs")
    assert total == 2
    usernames = {r["username"] for r in results}
    assert f"{marker}-alice" in usernames
    assert f"{marker}-bob" in usernames

    # Fetch one entry by ID directly and confirm full round-trip integrity.
    log_id = results[0]["log_id"]
    fetched = search_service.get_log_by_id(log_id, index_type="security_logs")
    assert fetched is not None
    assert fetched["upload_id"] == str(upload.id)

    # Clean up: delete both test documents so repeated runs stay isolated.
    for entry in results:
        search_service.delete_log(entry["log_id"], index_type="security_logs")


def test_search_matches_keyword_fields_not_just_message(
    db_session, opensearch_available, upload_service, search_service
):
    """Regression test for the bug found during manual testing: searching
    for a term that only appears in a keyword field (like `action`), not
    in `message`, must still return results."""
    if not opensearch_available:
        pytest.skip("OpenSearch not reachable; skipping keyword-field search regression test")

    marker = f"itest-{uuid.uuid4().hex[:8]}"
    csv_content = f"user,action\n{marker}-charlie,failed_login\n".encode("utf-8")

    upload = upload_service.process_upload(
        filename=f"{marker}.csv",
        file_bytes=csv_content,
        index_type="security_logs",
    )
    assert upload.status == "completed"

    time.sleep(1)

    total, results = search_service.search_logs(query="failed_login", index_type="security_logs")
    matching = [r for r in results if r["username"] == f"{marker}-charlie"]
    assert len(matching) == 1, (
        "Expected search for 'failed_login' to match the action field via "
        "wildcard query, not just the (empty) message field"
    )

    search_service.delete_log(matching[0]["log_id"], index_type="security_logs")