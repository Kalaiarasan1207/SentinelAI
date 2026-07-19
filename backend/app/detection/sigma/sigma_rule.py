"""SigmaRule — the parsed, in-memory representation of one Sigma rule.

Mirrors the shape of a real Sigma rule YAML file (title, id, level,
logsource, detection, tags) closely enough that anyone familiar with
Sigma will recognize the fields immediately, while staying a plain
dataclass (no YAML/file concerns here — that's sigma_parser's job).
"""
from dataclasses import dataclass, field
from typing import Any, Dict, List


@dataclass
class SigmaRule:
    rule_id: str
    title: str
    description: str = ""
    status: str = "stable"
    level: str = "medium"
    logsource: Dict[str, str] = field(default_factory=dict)
    detection: Dict[str, Any] = field(default_factory=dict)
    tags: List[str] = field(default_factory=list)
    enabled: bool = True
    source_file: str = ""

    @property
    def condition(self) -> str:
        """The rule's boolean condition expression, e.g. 'selection1 and not selection2'."""
        return str(self.detection.get("condition", ""))

    @property
    def selections(self) -> Dict[str, Any]:
        """All named selection blocks in the detection section, excluding
        the special 'condition' key."""
        return {k: v for k, v in self.detection.items() if k != "condition"}

    def __repr__(self) -> str:  # pragma: no cover - debug convenience only
        return f"<SigmaRule id={self.rule_id!r} title={self.title!r} level={self.level!r} enabled={self.enabled}>"