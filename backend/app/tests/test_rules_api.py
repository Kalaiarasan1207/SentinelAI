"""Tests for the /rules REST endpoints.

Uses FastAPI's dependency_overrides to inject a fake RuleManagementService,
so these tests exercise routing, role gating, and response shaping
without needing a real database.
"""
from datetime import datetime, timezone

import pytest

from app.dependencies.auth import get_current_user
from app.dependencies.services import get_rule_management_service
from app.schemas.auth import TokenPayload


class _FakeState:
    def __init__(self, **kwargs):
        for key, value in kwargs.items():
            setattr(self, key, value)


class FakeRuleManagementService:
    def __init__(self):
        self._rules = {
            "rule-1": _FakeState(
                rule_id="rule-1",
                title="Test Rule One",
                level="high",
                status="stable",
                enabled=True,
                source_file="rule-1.yml",
                tags=["attack.test"],
                content_hash="abc123",
                loaded_at=datetime.now(timezone.utc),
            )
        }

    def list_rules(self):
        return list(self._rules.values())

    def get_rule(self, rule_id):
        return self._rules.get(rule_id)

    def enable_rule(self, rule_id):
        rule = self._rules.get(rule_id)
        if rule is None:
            return None
        rule.enabled = True
        return rule

    def disable_rule(self, rule_id):
        rule = self._rules.get(rule_id)
        if rule is None:
            return None
        rule.enabled = False
        return rule

    def sync_from_disk(self):
        return list(self._rules.values())


@pytest.fixture()
def admin_client(app, client):
    app.dependency_overrides[get_current_user] = lambda: TokenPayload(
        sub="test-admin", role="admin", type="access"
    )
    app.dependency_overrides[get_rule_management_service] = lambda: FakeRuleManagementService()
    yield client
    app.dependency_overrides.clear()


def test_list_rules_returns_all(admin_client):
    response = admin_client.get("/api/v1/rules")
    assert response.status_code == 200
    body = response.json()
    assert len(body) == 1
    assert body[0]["rule_id"] == "rule-1"


def test_get_rule_found(admin_client):
    response = admin_client.get("/api/v1/rules/rule-1")
    assert response.status_code == 200
    assert response.json()["title"] == "Test Rule One"


def test_get_rule_not_found(admin_client):
    response = admin_client.get("/api/v1/rules/no-such-rule")
    assert response.status_code == 404


def test_enable_rule_as_admin(admin_client):
    response = admin_client.post("/api/v1/rules/rule-1/enable")
    assert response.status_code == 200
    assert response.json()["enabled"] is True


def test_disable_rule_as_admin(admin_client):
    response = admin_client.post("/api/v1/rules/rule-1/disable")
    assert response.status_code == 200
    assert response.json()["enabled"] is False


def test_disable_unknown_rule_returns_404(admin_client):
    response = admin_client.post("/api/v1/rules/no-such-rule/disable")
    assert response.status_code == 404


def test_reload_rules_as_admin(admin_client):
    response = admin_client.post("/api/v1/rules/reload")
    assert response.status_code == 200
    body = response.json()
    assert body["loaded_count"] == 1
    assert "rule-1" in body["rule_ids"]


def test_enable_rule_requires_admin_role(app, client):
    app.dependency_overrides[get_current_user] = lambda: TokenPayload(
        sub="test-viewer", role="viewer", type="access"
    )
    app.dependency_overrides[get_rule_management_service] = lambda: FakeRuleManagementService()
    response = client.post("/api/v1/rules/rule-1/enable")
    app.dependency_overrides.clear()
    assert response.status_code == 403


def test_reload_rules_requires_admin_role(app, client):
    app.dependency_overrides[get_current_user] = lambda: TokenPayload(
        sub="test-analyst", role="analyst", type="access"
    )
    app.dependency_overrides[get_rule_management_service] = lambda: FakeRuleManagementService()
    response = client.post("/api/v1/rules/reload")
    app.dependency_overrides.clear()
    assert response.status_code == 403


def test_list_rules_accessible_to_any_authenticated_role(app, client):
    app.dependency_overrides[get_current_user] = lambda: TokenPayload(
        sub="test-viewer", role="viewer", type="access"
    )
    app.dependency_overrides[get_rule_management_service] = lambda: FakeRuleManagementService()
    response = client.get("/api/v1/rules")
    app.dependency_overrides.clear()
    assert response.status_code == 200