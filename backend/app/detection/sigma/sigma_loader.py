"""Sigma rule directory loader.

Loads every .yml/.yaml file in a directory as a Sigma rule. A single
malformed rule file is logged and skipped rather than crashing the whole
load — one bad community rule shouldn't take down detection for every
other rule.
"""
from pathlib import Path
from typing import List

from app.detection.sigma.exceptions import SigmaRuleValidationError
from app.detection.sigma.sigma_parser import parse_rule_file
from app.detection.sigma.sigma_rule import SigmaRule
from app.logging.logger import get_logger

logger = get_logger(__name__)


def load_rules_from_directory(directory: str) -> List[SigmaRule]:
    """
    Load and validate every Sigma rule file (.yml/.yaml) found directly
    inside `directory`. Returns an empty list (with a warning logged) if
    the directory doesn't exist, rather than raising — a missing rules
    directory shouldn't prevent the application from starting.
    """
    directory_path = Path(directory)
    if not directory_path.is_dir():
        logger.warning("Sigma rules directory does not exist: %s", directory)
        return []

    rule_files = sorted(directory_path.glob("*.yml")) + sorted(directory_path.glob("*.yaml"))
    rules: List[SigmaRule] = []

    for rule_file in rule_files:
        try:
            rule = parse_rule_file(str(rule_file))
            rules.append(rule)
        except SigmaRuleValidationError as exc:
            logger.warning("Skipping invalid Sigma rule file %s: %s", rule_file, exc)
        except Exception as exc:  # noqa: BLE001 - one bad file must not stop the whole load
            logger.error("Unexpected error loading Sigma rule file %s: %s", rule_file, exc, exc_info=True)

    logger.info("Loaded %d Sigma rule(s) from %s (%d file(s) found)", len(rules), directory, len(rule_files))
    return rules