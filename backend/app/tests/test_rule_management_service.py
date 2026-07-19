"""Unit tests for RuleManagementService.

Uses a fake, in-memory repository (duck-typed to SigmaRuleRepository's
interface) plus the real SigmaDetector loaded against the actual sample
rules shipped in detection_rules/sigma/ — so these tests exercise real
rule-loading and matching behavior without needing a database.
"""
from datetime import datetime, timezone

import pytest

from app.detection.sigma.sigma_detector import SigmaDetector
from app.services.rule_management_service import RuleManagementService


class _FakeState:
    def __init__(self, **kwargs):
        for key, value in kwargs.items():
            setattr(self, key, value)


class FakeSigmaRuleRepository:
    """In-memory stand-in for SigmaRuleRepository, sufficient for testing
    RuleManagementService without a database."""

    def __init__(self):
        self._store = {}

    def get_by_rule_id(self, rule_id):
        return self._store.get(rule_id)

    def list_all(self):
        return list(self._store.values())

    def upsert(self, *, rule_id, title, level, status, source_file, tags, content_hash):
        existing = self._store.get(rule_id)
        if existing is None:
            state = _FakeState(
                rule_id=rule_id,
                title=title,
                level=level,
                status=status,
                enabled=True,
                source_file=source_file,
                tags=tags,
                content_hash=content_hash,
                loaded_at=datetime.now(timezone.utc),
            )
            self._store[rule_id] = state
            return state
        existing.title = title
        existing.level = level
        existing.status = status
        existing.source_file = source_file
        existing.tags = tags
        existing.content_hash = content_hash
        existing.loaded_at = datetime.now(timezone.utc)
        return existing

    def set_enabled(self, rule_id, enabled):
        state = self._store.get(rule_id)
        if state is None:
            return None
        state.enabled = enabled
        return state


@pytest.fixture()
def service():
    detector = SigmaDetector(rules=[])
    repository = FakeSigmaRuleRepository()
    return RuleManagementService(detector, repository, "detection_rules/sigma")


def test_sync_from_disk_loads_real_sample_rules(service):
    states = service.sync_from_disk()
    assert len(states) >= 4
    rule_ids = {s.rule_id for s in states}
    assert "sentinelai-failed-login-001" in rule_ids


def test_sync_from_disk_populates_detector(service):
    service.sync_from_disk()
    assert len(service.sigma_detector.rules) >= 4


def test_list_rules_matches_synced_count(service):
    states = service.sync_from_disk()
    assert len(service.list_rules()) == len(states)


def test_get_rule_returns_known_rule(service):
    service.sync_from_disk()
    rule = service.get_rule("sentinelai-failed-login-001")
    assert rule is not None
    assert rule.title == "Failed Login Attempt"


def test_get_rule_returns_none_for_unknown(service):
    service.sync_from_disk()
    assert service.get_rule("no-such-rule") is None


def test_disable_rule_updates_repository_and_detector(service):
    service.sync_from_disk()
    state = service.disable_rule("sentinelai-failed-login-001")

    assert state is not None
    assert state.enabled is False
    assert service.sigma_detector.get_rule("sentinelai-failed-login-001").enabled is False


def test_disable_rule_stops_detection(service):
    service.sync_from_disk()
    service.disable_rule("sentinelai-failed-login-001")

    results = service.sigma_detector.detect_single({"log_id": "x", "action": "failed_login"})
    assert not any(r.rule_id == "sentinelai-failed-login-001" for r in results)


def test_disabled_state_survives_resync():
    """The critical scenario: a rule disabled before a reload/restart
    must still be disabled after re-syncing from disk, even though the
    detector reloads all rules fresh from YAML (which defaults every
    rule back to enabled=True)."""
    detector = SigmaDetector(rules=[])
    repository = FakeSigmaRuleRepository()
    service = RuleManagementService(detector, repository, "detection_rules/sigma")

    service.sync_from_disk()
    service.disable_rule("sentinelai-failed-login-001")

    # Simulate an app restart: reload from disk again.
    service.sync_from_disk()

    assert detector.get_rule("sentinelai-failed-login-001").enabled is False
    assert service.get_rule("sentinelai-failed-login-001").enabled is False

    results = detector.detect_single({"log_id": "y", "action": "failed_login"})
    assert not any(r.rule_id == "sentinelai-failed-login-001" for r in results)


def test_enable_rule_restores_detection(service):
    service.sync_from_disk()
    service.disable_rule("sentinelai-failed-login-001")
    state = service.enable_rule("sentinelai-failed-login-001")

    assert state.enabled is True
    results = service.sigma_detector.detect_single({"log_id": "z", "action": "failed_login"})
    assert any(r.rule_id == "sentinelai-failed-login-001" for r in results)


def test_enable_disable_unknown_rule_returns_none(service):
    service.sync_from_disk()
    assert service.disable_rule("no-such-rule") is None
    assert service.enable_rule("no-such-rule") is None


def test_content_hash_is_populated(service):
    service.sync_from_disk()
    rule = service.get_rule("sentinelai-failed-login-001")
    assert rule.content_hash
    assert rule.content_hash != "unknown"