"""Integration tests for LogUploadRepository — run against a real
PostgreSQL test database (sentinelai_test), not mocks. These are the
tests that actually verify our SQLAlchemy models, column types, and
foreign keys behave correctly under a real database engine.

Skipped automatically (the session exits early, via conftest's
_setup_test_database fixture) if no test Postgres database is reachable.
"""
from datetime import datetime, timezone

import pytest

from app.models.log_upload import LogUpload, LogUploadStatus
from app.repositories.log_upload_repository import LogUploadRepository

pytestmark = pytest.mark.integration


def _make_upload(**overrides) -> LogUpload:
    defaults = dict(
        filename="test.csv",
        file_size_bytes=1024,
        file_format="csv",
        index_type="security_logs",
        status=LogUploadStatus.PENDING,
        uploaded_at=datetime.now(timezone.utc),
    )
    defaults.update(overrides)
    return LogUpload(**defaults)


def test_create_persists_upload_record(db_session):
    repo = LogUploadRepository(db_session)
    upload = repo.create(_make_upload(filename="firewall.csv"))

    assert upload.id is not None
    fetched = repo.get_by_id(upload.id)
    assert fetched is not None
    assert fetched.filename == "firewall.csv"
    assert fetched.status == LogUploadStatus.PENDING


def test_list_recent_orders_by_uploaded_at_desc(db_session):
    repo = LogUploadRepository(db_session)
    older = repo.create(
        _make_upload(filename="older.csv", uploaded_at=datetime(2026, 1, 1, tzinfo=timezone.utc))
    )
    newer = repo.create(
        _make_upload(filename="newer.csv", uploaded_at=datetime(2026, 6, 1, tzinfo=timezone.utc))
    )

    results = repo.list_recent(limit=10)
    result_ids = [r.id for r in results]
    assert result_ids.index(newer.id) < result_ids.index(older.id)


def test_list_by_status_filters_correctly(db_session):
    repo = LogUploadRepository(db_session)
    repo.create(_make_upload(filename="a.csv", status=LogUploadStatus.COMPLETED))
    repo.create(_make_upload(filename="b.csv", status=LogUploadStatus.FAILED))

    completed = repo.list_by_status(LogUploadStatus.COMPLETED)
    assert all(u.status == LogUploadStatus.COMPLETED for u in completed)
    assert any(u.filename == "a.csv" for u in completed)
    assert not any(u.filename == "b.csv" for u in completed)


def test_update_status_persists_all_fields(db_session):
    repo = LogUploadRepository(db_session)
    upload = repo.create(_make_upload())

    updated = repo.update_status(
        upload,
        status=LogUploadStatus.COMPLETED,
        total_records=10,
        indexed_records=9,
        failed_records=1,
        error_message="1 record failed",
        completed_at=datetime.now(timezone.utc),
    )

    assert updated.status == LogUploadStatus.COMPLETED
    assert updated.total_records == 10
    assert updated.indexed_records == 9
    assert updated.failed_records == 1
    assert updated.error_message == "1 record failed"
    assert updated.completed_at is not None


def test_count_all_reflects_created_rows(db_session):
    repo = LogUploadRepository(db_session)
    initial_count = repo.count_all()

    repo.create(_make_upload(filename="count-test-1.csv"))
    repo.create(_make_upload(filename="count-test-2.csv"))

    assert repo.count_all() == initial_count + 2