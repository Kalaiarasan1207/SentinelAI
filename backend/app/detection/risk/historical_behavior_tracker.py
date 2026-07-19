"""Historical behavior tracker.

Tracks, per entity (typically a username or source IP), how many times
that entity has been involved in ANY prior detection during this
process's uptime — a simple "is this a repeat offender" signal. An
account seeing its first-ever suspicious detection is treated
differently from one with a long history of prior detections.

Scope note: like EventFrequencyTracker, this is intentionally in-memory
and process-local, not a durable cross-restart history — Module 6's
persisted Incident records in PostgreSQL are the durable source of truth
for real historical behavior. This tracker gives risk scoring a fast,
zero-database-round-trip signal for real-time scoring.
"""
import threading
from collections import defaultdict
from typing import Dict, Optional


class HistoricalBehaviorTracker:
    def __init__(self) -> None:
        self._counts: Dict[str, int] = defaultdict(int)
        self._lock = threading.Lock()

    def record_and_count(self, entity_key: Optional[str]) -> int:
        """Record one prior-detection occurrence for `entity_key` and
        return the entity's total count so far (including this one).
        Returns 0 without recording anything if entity_key is falsy."""
        if not entity_key:
            return 0
        with self._lock:
            self._counts[entity_key] += 1
            return self._counts[entity_key]

    def count(self, entity_key: Optional[str]) -> int:
        if not entity_key:
            return 0
        with self._lock:
            return self._counts.get(entity_key, 0)

    def reset(self) -> None:
        with self._lock:
            self._counts.clear()