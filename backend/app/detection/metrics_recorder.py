"""Metrics recorder — in-memory, process-local counters and latency
samples for detection runs.

Scope note: this deliberately does NOT persist to PostgreSQL. Business
data (incidents, their severities, their resolution times) already lives
durably in the incidents table and is queried directly for those metrics
(see IncidentRepository.get_statistics /
get_average_response_time_seconds). This recorder only tracks
operational/performance signals — how many detection runs happened this
process's lifetime, and how long they took — which is standard practice
to keep in-memory (like application metrics in any monitoring system)
rather than writing to the primary database on every request.
"""
import threading
from collections import deque
from typing import Deque, Optional


class MetricsRecorder:
    def __init__(self, latency_window_size: int = 200) -> None:
        self._lock = threading.Lock()
        self._total_detect_runs = 0
        self._total_logs_scanned = 0
        self._total_detections_found = 0
        self._detection_latencies_ms: Deque[float] = deque(maxlen=latency_window_size)

    def record_detection_run(
        self, *, logs_scanned: int, detections_found: int, latency_ms: float
    ) -> None:
        with self._lock:
            self._total_detect_runs += 1
            self._total_logs_scanned += logs_scanned
            self._total_detections_found += detections_found
            self._detection_latencies_ms.append(latency_ms)

    def get_total_detect_runs(self) -> int:
        with self._lock:
            return self._total_detect_runs

    def get_total_logs_scanned(self) -> int:
        with self._lock:
            return self._total_logs_scanned

    def get_total_detections_found(self) -> int:
        with self._lock:
            return self._total_detections_found

    def get_average_latency_ms(self) -> Optional[float]:
        with self._lock:
            if not self._detection_latencies_ms:
                return None
            return round(sum(self._detection_latencies_ms) / len(self._detection_latencies_ms), 2)

    def get_last_latency_ms(self) -> Optional[float]:
        with self._lock:
            if not self._detection_latencies_ms:
                return None
            return round(self._detection_latencies_ms[-1], 2)

    def reset(self) -> None:
        with self._lock:
            self._total_detect_runs = 0
            self._total_logs_scanned = 0
            self._total_detections_found = 0
            self._detection_latencies_ms.clear()