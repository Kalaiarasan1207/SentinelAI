"""Integration tests for SigmaRuleRepository — run against a real
PostgreSQL test database, not mocks."""
from datetime import datetime, timezone

import pytest

from app.repositories.sigma_rule_repository import SigmaRuleRepository

pytestmark = pytest.mark.integration


def test_upsert_creates_new_rule_state(db_session):
    repo = SigmaRuleRepository(db_session)
    state = repo.upsert(
        rule_id="test-rule-001",
        title="Test Rule",
        level="high",
        status="stable",
        source_file="test.yml",
        tags=["attack.test"],
        content_hash="hash123",
    )
    assert state.rule_id == "test-rule-001"
    assert state.enabled is True  # new rules default to enabled


def test_upsert_preserves_enabled_on_update(db_session):
    repo = SigmaRuleRepository(db_session)
    repo.upsert(
        rule_id="test-rule-002",
        title="Original Title",
        level="medium",
        status="stable",
        source_file="test.yml",
        tags=[],
        content_hash="hash-v1",
    )
    repo.set_enabled("test-rule-002", False)

    # Simulate a reload: metadata changes, but enabled must stay False.
    updated = repo.upsert(
        rule_id="test-rule-002",
        title="Updated Title",
        level="high",
        status="stable",
        source_file="test.yml",
        tags=["new-tag"],
        content_hash="hash-v2",
    )
    assert updated.title == "Updated Title"
    assert updated.content_hash == "hash-v2"
    assert updated.enabled is False  # preserved despite metadata refresh


def test_get_by_rule_id_returns_none_when_missing(db_session):
    repo = SigmaRuleRepository(db_session)
    assert repo.get_by_rule_id("nonexistent-rule") is None


def test_set_enabled_returns_none_for_unknown_rule(db_session):
    repo = SigmaRuleRepository(db_session)
    assert repo.set_enabled("nonexistent-rule", False) is None


def test_list_all_returns_all_persisted_rules(db_session):
    repo = SigmaRuleRepository(db_session)
    repo.upsert(
        rule_id="test-rule-a", title="A", level="low", status="stable",
        source_file="a.yml", tags=[], content_hash="ha",
    )
    repo.upsert(
        rule_id="test-rule-b", title="B", level="low", status="stable",
        source_file="b.yml", tags=[], content_hash="hb",
    )
    all_rules = repo.list_all()
    rule_ids = {r.rule_id for r in all_rules}
    assert "test-rule-a" in rule_ids
    assert "test-rule-b" in rule_ids