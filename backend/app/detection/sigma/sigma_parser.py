"""Sigma rule parser — turns a YAML rule file (or an already-parsed dict)
into a validated SigmaRule instance.

Validation is intentionally strict: a rule missing required fields raises
SigmaRuleValidationError rather than being silently accepted with
defaults, since a malformed detection block matching nothing (or
everything) is worse than not loading the rule at all.
"""
from typing import Any, Dict

import yaml

from app.detection.sigma.exceptions import SigmaRuleValidationError
from app.detection.sigma.sigma_rule import SigmaRule

_REQUIRED_TOP_LEVEL_FIELDS = ("title", "detection")
_VALID_LEVELS = {"critical", "high", "medium", "low", "informational"}


def parse_rule_dict(data: Dict[str, Any], source_file: str = "") -> SigmaRule:
    """Validate and convert an already-parsed rule dict into a SigmaRule."""
    if not isinstance(data, dict):
        raise SigmaRuleValidationError(
            f"Rule content must be a mapping, got {type(data).__name__} ({source_file})"
        )

    for required_field in _REQUIRED_TOP_LEVEL_FIELDS:
        if required_field not in data:
            raise SigmaRuleValidationError(
                f"Rule is missing required field '{required_field}' ({source_file})"
            )

    detection = data["detection"]
    if not isinstance(detection, dict):
        raise SigmaRuleValidationError(
            f"Rule '{data.get('title')}' detection block must be a mapping ({source_file})"
        )

    if "condition" not in detection:
        raise SigmaRuleValidationError(
            f"Rule '{data.get('title')}' detection block is missing 'condition' ({source_file})"
        )

    selection_keys = [k for k in detection if k != "condition"]
    if not selection_keys:
        raise SigmaRuleValidationError(
            f"Rule '{data.get('title')}' has a condition but no selections defined ({source_file})"
        )

    level = str(data.get("level", "medium")).strip().lower()
    if level not in _VALID_LEVELS:
        raise SigmaRuleValidationError(
            f"Rule '{data.get('title')}' has invalid level '{level}'. "
            f"Must be one of: {', '.join(sorted(_VALID_LEVELS))} ({source_file})"
        )

    rule_id = str(data.get("id") or data["title"])

    return SigmaRule(
        rule_id=rule_id,
        title=str(data["title"]),
        description=str(data.get("description", "")),
        status=str(data.get("status", "stable")),
        level=level,
        logsource=dict(data.get("logsource") or {}),
        detection=detection,
        tags=list(data.get("tags") or []),
        enabled=True,
        source_file=source_file,
    )


def parse_rule_file(file_path: str) -> SigmaRule:
    """Read, parse, and validate a Sigma rule YAML file from disk."""
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
    except yaml.YAMLError as exc:
        raise SigmaRuleValidationError(f"Invalid YAML syntax in {file_path}: {exc}") from exc
    except OSError as exc:
        raise SigmaRuleValidationError(f"Could not read file {file_path}: {exc}") from exc

    if data is None:
        raise SigmaRuleValidationError(f"Rule file {file_path} is empty")

    return parse_rule_dict(data, source_file=file_path)