"""Tests for the health and version endpoints."""


def test_health_endpoint_returns_ok(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["environment"] == "testing"
    assert "database" in body
    assert "opensearch" in body


def test_version_endpoint_returns_app_metadata(client):
    response = client.get("/api/v1/version")
    assert response.status_code == 200
    body = response.json()
    assert body["app_name"] == "SentinelAI"
    assert "version" in body
    assert body["environment"] == "testing"


def test_login_with_mock_admin_credentials_succeeds(client):
    response = client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "changeme"},
    )
    assert response.status_code == 200
    body = response.json()
    assert "access_token" in body
    assert "refresh_token" in body
    assert body["role"] == "admin"


def test_login_with_invalid_credentials_returns_401(client):
    response = client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "wrong-password"},
    )
    assert response.status_code == 401