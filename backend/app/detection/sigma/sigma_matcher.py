"""Sigma rule matcher.

Evaluates a SigmaRule's `detection` block against one normalized log
entry. Two things make this more than a trivial dict-equality check:

1. Field lookup falls back into the log's `raw_log` blob. Our normalized
   schema (Sprint 2) only promotes a handful of common fields
   (source_ip, username, hostname, ...) to top-level, normalized keys —
   anything else from the original source file is preserved verbatim
   inside `raw_log`. Real Sigma rules often reference source-specific
   field names (e.g. "EventID", "CommandLine") that only exist in that
   original data, so the matcher checks both places.

2. Field modifiers (`|contains`, `|startswith`, `|endswith`, `|re`) are
   supported, matching Sigma's own modifier syntax, in addition to plain
   equality and OR-of-list-values.
"""
import json
import re
from typing import Any, Dict, Optional, Tuple

from app.detection.sigma.condition_evaluator import evaluate_condition
from app.detection.sigma.exceptions import SigmaConditionError
from app.detection.sigma.sigma_rule import SigmaRule
from app.logging.logger import get_logger

logger = get_logger(__name__)


def get_field_value(log_entry: Dict[str, Any], field_name: str) -> Optional[Any]:
    """Look up a field's value, checking normalized top-level fields
    first (case-insensitive), then falling back into the parsed
    `raw_log` blob for source-specific fields our normalizer didn't
    promote to the common schema."""
    if field_name in log_entry:
        return log_entry[field_name]

    lower_name = field_name.lower()
    for key, value in log_entry.items():
        if key.lower() == lower_name:
            return value

    raw_log = log_entry.get("raw_log")
    if raw_log:
        raw_dict = raw_log
        if isinstance(raw_log, str):
            try:
                raw_dict = json.loads(raw_log)
            except (TypeError, ValueError):
                raw_dict = None
        if isinstance(raw_dict, dict):
            for key, value in raw_dict.items():
                if key.lower() == lower_name:
                    return value

    return None


def _string_match(actual: Any, expected: Any, modifier: Optional[str]) -> bool:
    if actual is None:
        return False

    actual_str = str(actual).lower()
    expected_str = str(expected).lower()

    if modifier == "contains":
        return expected_str in actual_str
    if modifier == "startswith":
        return actual_str.startswith(expected_str)
    if modifier == "endswith":
        return actual_str.endswith(expected_str)
    if modifier == "re":
        try:
            return re.search(str(expected), str(actual), re.IGNORECASE) is not None
        except re.error as exc:
            logger.warning("Invalid regex modifier value %r: %s", expected, exc)
            return False

    return actual_str == expected_str


def _match_field_condition(log_entry: Dict[str, Any], field_key: str, expected_value: Any) -> bool:
    """field_key may be a plain field name ('action') or carry a Sigma
    modifier suffix ('action|contains')."""
    if "|" in field_key:
        field_name, modifier = field_key.split("|", 1)
    else:
        field_name, modifier = field_key, None

    actual_value = get_field_value(log_entry, field_name)

    if isinstance(expected_value, list):
        # Sigma semantics: a list of values for one field is an OR.
        return any(_string_match(actual_value, item, modifier) for item in expected_value)

    return _string_match(actual_value, expected_value, modifier)


def evaluate_selection(log_entry: Dict[str, Any], selection: Any) -> bool:
    """
    Evaluate one named selection block against a log entry.
    - A dict of field:value pairs is an AND across all fields.
    - A list of such dicts is an OR across the list (Sigma allows a
      selection to be a list of alternative field-maps).
    """
    if isinstance(selection, list):
        return any(evaluate_selection(log_entry, item) for item in selection)
    if isinstance(selection, dict):
        return all(_match_field_condition(log_entry, key, value) for key, value in selection.items())
    return False


def match_rule(rule: SigmaRule, log_entry: Dict[str, Any]) -> Tuple[bool, Dict[str, Any]]:
    """
    Evaluate a full Sigma rule (all selections + its condition) against
    one log entry. Returns (matched, matched_fields) where matched_fields
    contains the selection blocks that contributed to a True result, for
    inclusion in the resulting DetectionResult.
    """
    selection_results = {
        name: evaluate_selection(log_entry, selection) for name, selection in rule.selections.items()
    }

    try:
        matched = evaluate_condition(rule.condition, selection_results)
    except SigmaConditionError as exc:
        logger.warning("Could not evaluate condition for rule '%s': %s", rule.rule_id, exc)
        return False, {}

    if not matched:
        return False, {}

    matched_fields = {
        name: rule.selections[name] for name, result in selection_results.items() if result
    }
    return True, matched_fields