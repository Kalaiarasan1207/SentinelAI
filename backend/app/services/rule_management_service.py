"""Rule management service.

Bridges two things that both need to agree on which rules are
enabled/disabled:
  - The in-memory SigmaDetector (Module 2) — the actual object consulted
    on every detection run; fast, but resets to "everything enabled" on
    reload/restart since it just re-parses YAML files.
  - The persisted SigmaRuleRepository (this module) — survives restarts,
    but isn't consulted during detection itself.

`sync_from_disk()` is the reconciliation point: it reloads rules from
disk into the detector, then for each rule, upserts its metadata into the
repository and — critically — re-applies any previously persisted
`enabled=False` onto the freshly-loaded in-memory rule object, so a
disabled rule stays disabled across restarts/reloads.
"""
import hashlib
from typing import List, Optional

from app.detection.sigma.sigma_detector import SigmaDetector
from app.logging.logger import get_logger
from app.models.sigma_rule_state import SigmaRuleState
from app.repositories.sigma_rule_repository import SigmaRuleRepository

logger = get_logger(__name__)


def _hash_file_content(file_path: str) -> str:
    """Short SHA-256 hash of a rule file's raw content, used as a
    lightweight version fingerprint — changes whenever the file's
    content changes, regardless of the rule's own declared version field
    (many real-world Sigma rules don't carry one)."""
    try:
        with open(file_path, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()[:16]
    except OSError:
        return "unknown"


class RuleManagementService:
    def __init__(
        self,
        sigma_detector: SigmaDetector,
        repository: SigmaRuleRepository,
        rules_directory: str,
    ) -> None:
        self.sigma_detector = sigma_detector
        self.repository = repository
        self.rules_directory = rules_directory

    def sync_from_disk(self) -> List[SigmaRuleState]:
        """
        Reload all rules from disk into the detector, upsert each one's
        metadata into the repository, and re-apply any persisted
        enabled=False overrides onto the freshly-loaded in-memory rules.
        Returns the resulting list of persisted rule states.
        """
        self.sigma_detector.reload_rules(self.rules_directory)

        states: List[SigmaRuleState] = []
        for rule in self.sigma_detector.rules:
            content_hash = _hash_file_content(rule.source_file)
            state = self.repository.upsert(
                rule_id=rule.rule_id,
                title=rule.title,
                level=rule.level,
                status=rule.status,
                source_file=rule.source_file,
                tags=rule.tags,
                content_hash=content_hash,
            )
            if not state.enabled:
                rule.enabled = False
            states.append(state)

        logger.info("Rule sync complete: %d rule(s) synced from %s", len(states), self.rules_directory)
        return states

    def list_rules(self) -> List[SigmaRuleState]:
        return self.repository.list_all()

    def get_rule(self, rule_id: str) -> Optional[SigmaRuleState]:
        return self.repository.get_by_rule_id(rule_id)

    def enable_rule(self, rule_id: str) -> Optional[SigmaRuleState]:
        state = self.repository.set_enabled(rule_id, True)
        if state is None:
            return None
        self.sigma_detector.enable_rule(rule_id)
        return state

    def disable_rule(self, rule_id: str) -> Optional[SigmaRuleState]:
        state = self.repository.set_enabled(rule_id, False)
        if state is None:
            return None
        self.sigma_detector.disable_rule(rule_id)
        return state