"""Asset importance registry.

Loads a small YAML config mapping hostname patterns (wildcards allowed,
e.g. "dc-*") to an importance tier, similarly to how Sigma rules
(Module 2) are loaded from a directory of config files rather than
hardcoded in Python. A domain controller getting flagged matters more
than a disposable test VM getting flagged — this is what lets risk
scoring reflect that.
"""
import os
from typing import List, Optional, Tuple

import yaml

from app.logging.logger import get_logger

logger = get_logger(__name__)

#: Points added to the risk score based on an asset's importance tier.
IMPORTANCE_WEIGHTS = {
    "critical": 20,
    "high": 12,
    "medium": 5,
    "low": 0,
}

_VALID_TIERS = set(IMPORTANCE_WEIGHTS.keys())
_DEFAULT_TIER = "medium"


class AssetImportanceRegistry:
    def __init__(self, config_path: str) -> None:
        self.config_path = config_path
        self._patterns: List[Tuple[str, str]] = []
        self._default_importance = _DEFAULT_TIER
        self._load()

    def _load(self) -> None:
        self._patterns = []
        self._default_importance = _DEFAULT_TIER

        if not os.path.isfile(self.config_path):
            logger.warning(
                "Asset importance config not found at %s; every asset will use the "
                "default importance tier ('%s')",
                self.config_path,
                _DEFAULT_TIER,
            )
            return

        try:
            with open(self.config_path, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f) or {}
        except yaml.YAMLError as exc:
            logger.error("Invalid asset importance config at %s: %s", self.config_path, exc)
            return

        default = str(data.get("default_importance", _DEFAULT_TIER)).lower()
        if default in _VALID_TIERS:
            self._default_importance = default
        else:
            logger.warning("Invalid default_importance '%s'; falling back to '%s'", default, _DEFAULT_TIER)

        for entry in data.get("assets") or []:
            pattern = entry.get("pattern")
            importance = str(entry.get("importance", _DEFAULT_TIER)).lower()
            if not pattern:
                logger.warning("Skipping asset importance entry with no 'pattern': %s", entry)
                continue
            if importance not in _VALID_TIERS:
                logger.warning(
                    "Skipping asset importance entry with invalid importance '%s' for pattern '%s'",
                    importance,
                    pattern,
                )
                continue
            self._patterns.append((pattern, importance))

        logger.info(
            "Loaded %d asset importance pattern(s) from %s (default='%s')",
            len(self._patterns),
            self.config_path,
            self._default_importance,
        )

    def reload(self) -> None:
        self._load()

    def get_importance(self, hostname: Optional[str]) -> str:
        """Return the importance tier ('critical'|'high'|'medium'|'low')
        for a hostname, matching against configured wildcard patterns in
        order, falling back to the configured default if nothing matches
        (or if hostname is missing)."""
        if not hostname:
            return self._default_importance

        import fnmatch

        lower_hostname = hostname.lower()
        for pattern, importance in self._patterns:
            if fnmatch.fnmatch(lower_hostname, pattern.lower()):
                return importance
        return self._default_importance

    def get_importance_weight(self, hostname: Optional[str]) -> int:
        """Return the numeric score bonus (0-20) for a hostname's importance tier."""
        importance = self.get_importance(hostname)
        return IMPORTANCE_WEIGHTS.get(importance, IMPORTANCE_WEIGHTS[_DEFAULT_TIER])