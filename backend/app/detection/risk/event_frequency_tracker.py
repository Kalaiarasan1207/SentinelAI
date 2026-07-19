"""Event frequency tracker.

Tracks how many times a given (rule/detector + entity) combination has
occurred within a recent sliding time window, in memory. A rule that
fires once is noise; the same rule firing 10 times against the same
account in the last hour is a pattern.

Scope note: this is deliberately process-local and in-memory, not
persisted to PostgreSQL. Module 6 (Incident Generation) persists actual
incidents durably across restarts — that's the right place for
long-term historical record-keeping. This tracker exists purely to give
risk scoring a fast, real-time "is this happening repeatedly right now"
signal without a database round-trip on every single detection.
"""
import threading
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from typing import Deque, Dict


class EventFrequencyTracker:
    def __init__(self, window_minutes: int = 60) -> None:
        self.window = timedelta(minutes=window_minutes)
        self._events: Dict[str, Deque[datetime]] = defaultdict(deque)
        self._lock = threading.Lock()

    def _prune_locked(self, key: str, now: datetime) -> None:
        bucket = self._events[key]
        cutoff = now - self.window
        while bucket and bucket[0] < cutoff:
            bucket.popleft()

    def record_and_count(self, key: str) -> int:
        """Record one occurrence of `key` right now, then return the
        total count of occurrences within the current sliding window
        (including this one)."""
        now = datetime.now(timezone.utc)
        with self._lock:
            self._prune_locked(key, now)
            self._events[key].append(now)
            return len(self._events[key])

    def count(self, key: str) -> int:
        """Return the current occurrence count within the window,
        without recording a new occurrence."""
        now = datetime.now(timezone.utc)
        with self._lock:
            self._prune_locked(key, now)
            return len(self._events[key])

    def reset(self) -> None:
        with self._lock:
            self._events.clear()