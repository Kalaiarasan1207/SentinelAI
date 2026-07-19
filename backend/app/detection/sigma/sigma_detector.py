"""SigmaDetector — the concrete BaseDetector implementation that plugs
Sigma rule matching into the DetectionEngine built in Module 1.

Basic enable/disable of individual rules lives here since it's a
detector-local, in-memory concern (Module 1's engine already supports
enabling/disabling whole detectors; this adds finer-grained control over
individual rules within the Sigma detector). Module 3 builds persistence
and a REST API around this same enable/disable capability.
"""
from typing import Any, Dict, List, Optional

from app.detection.detector_base import BaseDetector, DetectionResult, DetectionSource
from app.detection.sigma.sigma_loader import load_rules_from_directory
from app.detection.sigma.sigma_matcher import match_rule
from app.detection.sigma.sigma_rule import SigmaRule
from app.logging.logger import get_logger

logger = get_logger(__name__)


class SigmaDetector(BaseDetector):
    name = "sigma_rule_detector"

    def __init__(self, rules: Optional[List[SigmaRule]] = None) -> None:
        self.rules: List[SigmaRule] = rules or []

    @classmethod
    def from_directory(cls, directory: str) -> "SigmaDetector":
        """Convenience constructor: load all rules from a directory and
        build a ready-to-use detector."""
        return cls(rules=load_rules_from_directory(directory))

    def reload_rules(self, directory: str) -> int:
        """Reload all rules from disk, replacing the current rule set.
        Returns the number of rules loaded. Any rule that was previously
        disabled will come back enabled by default, since the reload
        parses fresh SigmaRule instances from the files — Module 3's rule
        repository is responsible for persisting/reapplying enabled
        state across reloads once rule management has a database-backed
        source of truth."""
        self.rules = load_rules_from_directory(directory)
        return len(self.rules)

    def get_rule(self, rule_id: str) -> Optional[SigmaRule]:
        return next((r for r in self.rules if r.rule_id == rule_id), None)

    def enable_rule(self, rule_id: str) -> bool:
        rule = self.get_rule(rule_id)
        if rule is None:
            return False
        rule.enabled = True
        return True

    def disable_rule(self, rule_id: str) -> bool:
        rule = self.get_rule(rule_id)
        if rule is None:
            return False
        rule.enabled = False
        return True

    def detect_single(self, log_entry: Dict[str, Any]) -> List[DetectionResult]:
        results: List[DetectionResult] = []

        for rule in self.rules:
            if not rule.enabled:
                continue

            matched, matched_fields = match_rule(rule, log_entry)
            if not matched:
                continue

            description = rule.title
            if rule.description:
                description = f"{rule.title} — {rule.description}"

            results.append(
                DetectionResult(
                    source=DetectionSource.SIGMA_RULE,
                    rule_id=rule.rule_id,
                    rule_level=rule.level,
                    description=description,
                    matched_fields=matched_fields,
                    metadata={
                        "tags": rule.tags,
                        "status": rule.status,
                        "source_file": rule.source_file,
                        "logsource": rule.logsource,
                    },
                )
            )

        return results