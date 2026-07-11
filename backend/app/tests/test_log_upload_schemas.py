"""Unit tests for LogUpload schemas — pure validation logic, no DB needed.
DB-backed repository tests are added in a later Sprint 2 module once a
test-database fixture exists."""
import uuid
from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.models.log_upload import LogUploadStatus
from app.schemas.log_upload import LogUploadCreate, LogUploadRead


def test_log_upload_create_accepts_valid_payload():
    payload = LogUploadCreate(
        filename="firewall_2026-07-11.csv",
        file_size_bytes=1024,
        file_format="csv",
        index_type="security_logs",
    )
    assert payload.filename == "firewall_2026-07-11.csv"
    assert payload.uploaded_by is None


def test_log_upload_create_rejects_negative_file_size():
    with pytest.raises(ValidationError):
        LogUploadCreate(
            filename="bad.csv",
            file_size_bytes=-1,
            file_format="csv",
            index_type="security_logs",
        )


def test_log_upload_read_serializes_from_object_attributes():
    class FakeUpload:
        id = uuid.uuid4()
        filename = "app.json"
        file_size_bytes = 2048
        file_format = "json"
        index_type = "application_logs"
        status = LogUploadStatus.COMPLETED
        total_records = 100
        indexed_records = 100
        failed_records = 0
        error_message = None
        uploaded_by = None
        uploaded_at = datetime.now(timezone.utc)
        completed_at = datetime.now(timezone.utc)
        created_at = datetime.now(timezone.utc)
        updated_at = datetime.now(timezone.utc)

    result = LogUploadRead.model_validate(FakeUpload())
    assert result.status == LogUploadStatus.COMPLETED
    assert result.indexed_records == 100