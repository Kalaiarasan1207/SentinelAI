"""Tests for the Sprint 3 Module 2 Sigma rule engine.

Covers the condition expression evaluator in isolation, rule parsing and
validation (including rejecting malformed rules), the directory loader
against the real `detection_rules/sigma/` sample rules shipped with the
project, field/selection matching (including the raw_log fallback), and
the end-to-end SigmaDetector against synthetic normalized log entries
shaped like Sprint 2's normalizer output.
"""
import textwrap

import pytest
import yaml

from app.detection.detector_base import DetectionSource
from app.detection.sigma.condition_evaluator import evaluate_condition
from app.detection.sigma.exceptions import SigmaConditionError, SigmaRuleValidationError
from app.detection.sigma.sigma_detector import SigmaDetector
from app.detection.sigma.sigma_loader import load_rules_from_directory
from app.detection.sigma.sigma_matcher import evaluate_selection, get_field_value, match_rule
from app.detection.sigma.sigma_parser import parse_rule_dict, parse_rule_file

# --- Condition evaluator -------------------------------------------------


def test_single_selection_condition():
    assert evaluate_condition("selection", {"selection": True}) is True
    assert evaluate_condition("selection", {"selection": False}) is False


def test_and_condition():
    assert evaluate_condition("a and b", {"a": True, "b": True}) is True
    assert evaluate_condition("a and b", {"a": True, "b": False}) is False


def test_or_condition():
    assert evaluate_condition("a or b", {"a": False, "b": True}) is True
    assert evaluate_condition("a or b", {"a": False, "b": False}) is False


def test_not_condition():
    assert evaluate_condition("not a", {"a": False}) is True
    assert evaluate_condition("not a", {"a": True}) is False


def test_parentheses_change_precedence():
    # Without parens: a or (b and c) -- with parens forcing (a or b) and c
    selections = {"a": True, "b": False, "c": False}
    assert evaluate_condition("a or b and c", selections) is True
    assert evaluate_condition("(a or b) and c", selections) is False


def test_all_of_them():
    assert evaluate_condition("all of them", {"a": True, "b": True}) is True
    assert evaluate_condition("all of them", {"a": True, "b": False}) is False


def test_one_of_them():
    assert evaluate_condition("1 of them", {"a": False, "b": True}) is True
    assert evaluate_condition("1 of them", {"a": False, "b": False}) is False


def test_wildcard_pattern_of():
    selections = {"selection_a": True, "selection_b": False, "other": True}
    assert evaluate_condition("1 of selection_*", selections) is True
    assert evaluate_condition("all of selection_*", selections) is False


def test_numeric_of_threshold():
    selections = {"a": True, "b": True, "c": False}
    assert evaluate_condition("2 of them", selections) is True
    assert evaluate_condition("3 of them", selections) is False


def test_unknown_selection_raises():
    with pytest.raises(SigmaConditionError):
        evaluate_condition("nonexistent_selection", {"a": True})


def test_empty_condition_raises():
    with pytest.raises(SigmaConditionError):
        evaluate_condition("", {"a": True})


def test_unbalanced_parens_raises():
    with pytest.raises(SigmaConditionError):
        evaluate_condition("(a and b", {"a": True, "b": True})


# --- Parser / validation -------------------------------------------------


def test_parse_valid_rule_dict():
    data = {
        "title": "Test Rule",
        "id": "test-001",
        "level": "high",
        "detection": {"selection": {"action": "login"}, "condition": "selection"},
    }
    rule = parse_rule_dict(data, source_file="test.yml")
    assert rule.rule_id == "test-001"
    assert rule.title == "Test Rule"
    assert rule.level == "high"
    assert rule.condition == "selection"
    assert "selection" in rule.selections


def test_parse_rule_missing_title_raises():
    data = {"detection": {"selection": {"a": "b"}, "condition": "selection"}}
    with pytest.raises(SigmaRuleValidationError):
        parse_rule_dict(data)


def test_parse_rule_missing_detection_raises():
    data = {"title": "No Detection"}
    with pytest.raises(SigmaRuleValidationError):
        parse_rule_dict(data)


def test_parse_rule_missing_condition_raises():
    data = {"title": "No Condition", "detection": {"selection": {"a": "b"}}}
    with pytest.raises(SigmaRuleValidationError):
        parse_rule_dict(data)


def test_parse_rule_no_selections_raises():
    data = {"title": "No Selections", "detection": {"condition": "selection"}}
    with pytest.raises(SigmaRuleValidationError):
        parse_rule_dict(data)


def test_parse_rule_invalid_level_raises():
    data = {
        "title": "Bad Level",
        "level": "super-mega-critical",
        "detection": {"selection": {"a": "b"}, "condition": "selection"},
    }
    with pytest.raises(SigmaRuleValidationError):
        parse_rule_dict(data)


def test_parse_rule_defaults_id_to_title_if_missing():
    data = {
        "title": "Unnamed ID Rule",
        "detection": {"selection": {"a": "b"}, "condition": "selection"},
    }
    rule = parse_rule_dict(data)
    assert rule.rule_id == "Unnamed ID Rule"


def test_parse_rule_file_invalid_yaml_raises(tmp_path):
    bad_file = tmp_path / "bad.yml"
    bad_file.write_text("title: [unclosed", encoding="utf-8")
    with pytest.raises(SigmaRuleValidationError):
        parse_rule_file(str(bad_file))


def test_parse_rule_file_valid(tmp_path):
    content = textwrap.dedent(
        """
        title: File Based Rule
        level: medium
        detection:
          selection:
            action: login
          condition: selection
        """
    )
    rule_file = tmp_path / "rule.yml"
    rule_file.write_text(content, encoding="utf-8")
    rule = parse_rule_file(str(rule_file))
    assert rule.title == "File Based Rule"


# --- Loader ---------------------------------------------------------------


def test_loader_returns_empty_for_missing_directory():
    rules = load_rules_from_directory("/nonexistent/path/for/sure")
    assert rules == []


def test_loader_skips_invalid_and_loads_valid(tmp_path):
    valid = textwrap.dedent(
        """
        title: Valid Rule
        detection:
          selection:
            action: login
          condition: selection
        """
    )
    invalid = "title: [broken yaml"

    (tmp_path / "valid.yml").write_text(valid, encoding="utf-8")
    (tmp_path / "invalid.yml").write_text(invalid, encoding="utf-8")

    rules = load_rules_from_directory(str(tmp_path))
    assert len(rules) == 1
    assert rules[0].title == "Valid Rule"


def test_loader_loads_real_shipped_sample_rules():
    """Regression check against the actual sample rules shipped in
    backend/detection_rules/sigma/ — ensures the real files stay valid."""
    rules = load_rules_from_directory("detection_rules/sigma")
    assert len(rules) >= 4
    rule_ids = {r.rule_id for r in rules}
    assert "sentinelai-failed-login-001" in rule_ids
    assert "sentinelai-suspicious-admin-002" in rule_ids


# --- Matcher: field lookup and selection evaluation -----------------------


def test_get_field_value_finds_normalized_field():
    log_entry = {"username": "alice", "raw_log": "{}"}
    assert get_field_value(log_entry, "username") == "alice"


def test_get_field_value_case_insensitive():
    log_entry = {"username": "alice"}
    assert get_field_value(log_entry, "USERNAME") == "alice"


def test_get_field_value_falls_back_to_raw_log():
    log_entry = {"username": "alice", "raw_log": '{"EventID": "4625"}'}
    assert get_field_value(log_entry, "EventID") == "4625"


def test_get_field_value_returns_none_when_absent():
    log_entry = {"username": "alice", "raw_log": "{}"}
    assert get_field_value(log_entry, "nonexistent_field") is None


def test_evaluate_selection_contains_modifier():
    log_entry = {"action": "failed_login_attempt"}
    selection = {"action|contains": "failed_login"}
    assert evaluate_selection(log_entry, selection) is True


def test_evaluate_selection_list_value_is_or():
    log_entry = {"severity": "error"}
    selection = {"severity": ["critical", "error"]}
    assert evaluate_selection(log_entry, selection) is True

    log_entry2 = {"severity": "informational"}
    assert evaluate_selection(log_entry2, selection) is False


def test_evaluate_selection_multiple_fields_is_and():
    selection = {"action": "login", "username|contains": "admin"}
    assert evaluate_selection({"action": "login", "username": "admin_bob"}, selection) is True
    assert evaluate_selection({"action": "logout", "username": "admin_bob"}, selection) is False


def test_match_rule_returns_matched_fields():
    data = {
        "title": "T",
        "detection": {"selection": {"action": "login"}, "condition": "selection"},
    }
    rule = parse_rule_dict(data)
    matched, matched_fields = match_rule(rule, {"action": "login"})
    assert matched is True
    assert "selection" in matched_fields


# --- SigmaDetector end-to-end ----------------------------------------------


def test_sigma_detector_detects_failed_login():
    detector = SigmaDetector.from_directory("detection_rules/sigma")
    results = detector.detect_single({"log_id": "1", "action": "failed_login", "message": ""})
    assert len(results) >= 1
    assert any(r.rule_id == "sentinelai-failed-login-001" for r in results)
    assert all(r.source == DetectionSource.SIGMA_RULE for r in results)


def test_sigma_detector_no_match_returns_empty():
    detector = SigmaDetector.from_directory("detection_rules/sigma")
    results = detector.detect_single({"log_id": "2", "action": "login", "severity": "informational"})
    assert results == []


def test_sigma_detector_disable_rule_stops_matching():
    detector = SigmaDetector.from_directory("detection_rules/sigma")
    assert detector.disable_rule("sentinelai-failed-login-001") is True

    results = detector.detect_single({"log_id": "3", "action": "failed_login"})
    assert not any(r.rule_id == "sentinelai-failed-login-001" for r in results)


def test_sigma_detector_enable_rule_resumes_matching():
    detector = SigmaDetector.from_directory("detection_rules/sigma")
    detector.disable_rule("sentinelai-failed-login-001")
    detector.enable_rule("sentinelai-failed-login-001")

    results = detector.detect_single({"log_id": "4", "action": "failed_login"})
    assert any(r.rule_id == "sentinelai-failed-login-001" for r in results)


def test_sigma_detector_disable_unknown_rule_returns_false():
    detector = SigmaDetector.from_directory("detection_rules/sigma")
    assert detector.disable_rule("no-such-rule") is False


def test_sigma_detector_reload_rules():
    detector = SigmaDetector(rules=[])
    assert detector.rules == []
    count = detector.reload_rules("detection_rules/sigma")
    assert count >= 4
    assert len(detector.rules) == count


def test_sigma_detector_result_includes_rule_metadata():
    detector = SigmaDetector.from_directory("detection_rules/sigma")
    results = detector.detect_single({"log_id": "5", "action": "failed_login"})
    result = next(r for r in results if r.rule_id == "sentinelai-failed-login-001")
    assert result.rule_level == "high"
    assert "tags" in result.metadata
    assert "attack.credential_access" in result.metadata["tags"]