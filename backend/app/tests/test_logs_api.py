"""Tests for the /logs REST endpoints.

Uses FastAPI's dependency_overrides to inject fake services, so these
tests exercise routing, request validation, and response shaping without
needing a real database or OpenSearch connection.
"""
import io

import pytest

from app.dependencies.auth import get_current_user
from app.dependencies.services import get_log_search_service, get_log_upload_service
from app.models.log_upload import LogUpload, LogUploadStatus
from app.schemas.auth import TokenPayload


class FakeLogSearchService:
    def search_logs(self, **kwargs):
        return 1, [
            {
                "log_id": "abc-123",
                "upload_id": "upload-1",
                "timestamp": "2026-07-11T10:00:00+00:00",
                "ingested_at": "2026-07-11T10:00:01+00:00",
                "source_ip": "192.168.1.10",
                "destination_ip": None,
                "username": "alice",
                "hostname": "host-1",
                "event_type": "login",
                "severity": "informational",
                "protocol": None,
                "action": "success",
                "message": "User login",
                "raw_log": "{}",
                "source_file": "test.csv",
                "source_format": "csv",
                "index": "sentinelai-security_logs",
            }
        ]

    def get_log_by_id(self, log_id, index_type=None):
        if log_id == "missing":
            return None
        return {
            "log_id": log_id,
            "upload_id": "upload-1",
            "timestamp": "2026-07-11T10:00:00+00:00",
            "ingested_at": None,
            "source_ip": None,
            "destination_ip": None,
            "username": None,
            "hostname": None,
            "event_type": None,
            "severity": "informational",
            "protocol": None,
            "action": None,
            "message": "test",
            "raw_log": None,
            "source_file": "test.csv",
            "source_format": "csv",
            "index": "sentinelai-security_logs",
        }

    def delete_log(self, log_id, index_type=None):
        return log_id != "missing"

    def get_statistics(self, index_type=None):
        return {
            "total_logs": 42,
            "by_severity": [{"severity": "informational", "count": 40}, {"severity": "error", "count": 2}],
            "by_day": [{"date": "2026-07-11", "count": 42}],
            "index_type": index_type,
        }


class FakeLogUploadService:
    def process_upload(self, *, filename, file_bytes, index_type, uploaded_by=None):
        upload = LogUpload(
            filename=filename,
            file_size_bytes=len(file_bytes),
            file_format="csv",
            index_type=index_type,
            status=LogUploadStatus.COMPLETED,
            total_records=1,
            indexed_records=1,
            failed_records=0,
            uploaded_by=uploaded_by,
        )
        import uuid
        from datetime import datetime, timezone

        upload.id = uuid.uuid4()
        upload.uploaded_at = datetime.now(timezone.utc)
        upload.created_at = datetime.now(timezone.utc)
        upload.updated_at = datetime.now(timezone.utc)
        return upload


@pytest.fixture()
def authed_client(app, client):
    app.dependency_overrides[get_current_user] = lambda: TokenPayload(
        sub="test-user", role="admin", type="access"
    )
    app.dependency_overrides[get_log_search_service] = lambda: FakeLogSearchService()
    app.dependency_overrides[get_log_upload_service] = lambda: FakeLogUploadService()
    yield client
    app.dependency_overrides.clear()


def test_list_logs_returns_items(authed_client):
    response = authed_client.get("/api/v1/logs")
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert body["items"][0]["username"] == "alice"


def test_search_logs_requires_query_param(authed_client):
    response = authed_client.get("/api/v1/logs/search")
    assert response.status_code == 422


def test_search_logs_returns_results(authed_client):
    response = authed_client.get("/api/v1/logs/search", params={"q": "login"})
    assert response.status_code == 200
    assert response.json()["total"] == 1


def test_get_statistics(authed_client):
    response = authed_client.get("/api/v1/logs/statistics")
    assert response.status_code == 200
    body = response.json()
    assert body["total_logs"] == 42
    assert len(body["by_severity"]) == 2


def test_get_log_entry_found(authed_client):
    response = authed_client.get("/api/v1/logs/abc-123")
    assert response.status_code == 200
    assert response.json()["log_id"] == "abc-123"


def test_get_log_entry_not_found(authed_client):
    response = authed_client.get("/api/v1/logs/missing")
    assert response.status_code == 404


def test_delete_log_entry_success(authed_client):
    response = authed_client.delete("/api/v1/logs/abc-123")
    assert response.status_code == 204


def test_delete_log_entry_not_found(authed_client):
    response = authed_client.delete("/api/v1/logs/missing")
    assert response.status_code == 404


def test_reindex_requires_admin_role(app, client):
    app.dependency_overrides[get_current_user] = lambda: TokenPayload(
        sub="test-user", role="viewer", type="access"
    )
    response = client.post("/api/v1/logs/reindex")
    app.dependency_overrides.clear()
    assert response.status_code == 403


def test_upload_endpoint_returns_created_upload(authed_client):
    file_content = b"user,action\nalice,login\n"
    response = authed_client.post(
        "/api/v1/logs/upload",
        files={"file": ("test.csv", io.BytesIO(file_content), "text/csv")},
        data={"index_type": "security_logs"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "completed"
    assert body["filename"] == "test.csv"