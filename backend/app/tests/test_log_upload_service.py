"""Tests for LogUploadService.

Uses a fake, in-memory repository (duck-typed to the same interface as
LogUploadRepository) so these tests need neither a real Postgres nor a
real OpenSearch connection — bulk_index_documents is mocked instead.
"""
from unittest.mock import patch

import pytest

from app.exceptions.custom_exceptions import (
    FileTooLargeError,
    UnsupportedFileFormatError,
    ValidationError,
)
from app.models.log_upload import LogUpload, LogUploadStatus
from app.services.log_upload_service import LogUploadService


class FakeLogUploadRepository:
    """In-memory stand-in for LogUploadRepository, sufficient for testing
    LogUploadService without a database."""

    def __init__(self) -> None:
        self.saved: list[LogUpload] = []

    def create(self, entity: LogUpload) -> LogUpload:
        self.saved.append(entity)
        return entity

    def update_status(self, upload: LogUpload, **kwargs) -> LogUpload:
        for key, value in kwargs.items():
            if value is not None:
                setattr(upload, key, value)
        return upload


@pytest.fixture()
def service():
    return LogUploadService(FakeLogUploadRepository())


def test_rejects_unsupported_extension(service):
    with pytest.raises(UnsupportedFileFormatError):
        service.process_upload(
            filename="malware.exe",
            file_bytes=b"binary content",
            index_type="security_logs",
        )


def test_rejects_oversized_file(service):
    from app.config.settings import get_settings

    settings = get_settings()
    oversized = b"x" * ((settings.MAX_UPLOAD_FILE_SIZE_MB * 1024 * 1024) + 1)
    with pytest.raises(FileTooLargeError):
        service.process_upload(
            filename="huge.csv", file_bytes=oversized, index_type="security_logs"
        )


def test_rejects_empty_file(service):
    with pytest.raises(ValidationError):
        service.process_upload(filename="empty.csv", file_bytes=b"", index_type="security_logs")


def test_rejects_invalid_index_type(service):
    with pytest.raises(ValidationError):
        service.process_upload(
            filename="valid.csv",
            file_bytes=b"user,action\nalice,login\n",
            index_type="not_a_real_index",
        )


@patch("app.services.log_upload_service.bulk_index_documents")
def test_successful_upload_marks_completed(mock_bulk, service):
    mock_bulk.return_value = (2, [])

    result = service.process_upload(
        filename="firewall.csv",
        file_bytes=b"user,action\nalice,login\nbob,logout\n",
        index_type="security_logs",
    )

    assert result.status == LogUploadStatus.COMPLETED
    assert result.total_records == 2
    assert result.indexed_records == 2
    assert result.failed_records == 0
    assert result.error_message is None


@patch("app.services.log_upload_service.bulk_index_documents")
def test_partial_indexing_failure_still_completes_with_error_note(mock_bulk, service):
    mock_bulk.return_value = (1, [{"index": {"error": "mapping conflict"}}])

    result = service.process_upload(
        filename="mixed.csv",
        file_bytes=b"user,action\nalice,login\nbob,logout\n",
        index_type="security_logs",
    )

    assert result.status == LogUploadStatus.COMPLETED
    assert result.failed_records == 1
    assert "failed to process" in result.error_message


@patch("app.services.log_upload_service.bulk_index_documents")
def test_opensearch_unavailable_marks_upload_failed_and_raises(mock_bulk, service):
    mock_bulk.side_effect = ConnectionError("OpenSearch cluster unreachable")

    with pytest.raises(ConnectionError):
        service.process_upload(
            filename="firewall.csv",
            file_bytes=b"user,action\nalice,login\n",
            index_type="security_logs",
        )

    saved_upload = service.log_upload_repository.saved[0]
    assert saved_upload.status == LogUploadStatus.FAILED
    assert saved_upload.error_message is not None


@patch("app.services.log_upload_service.bulk_index_documents")
def test_empty_parsed_result_marks_failed(mock_bulk, service):
    mock_bulk.return_value = (0, [])
    result = service.process_upload(
        filename="header_only.csv",
        file_bytes=b"user,action\n",
        index_type="security_logs",
    )
    assert result.status == LogUploadStatus.FAILED