"""Metrics service — assembles the full /metrics response from three
distinct sources, each queried from wherever it genuinely lives:
  - total_logs: OpenSearch aggregation (Sprint 2's LogSearchService)
  - total_incidents, severity_distribution, average_response_time:
    durable PostgreSQL queries (IncidentRepository)
  - total_detections, detection_latency: in-memory operational counters
    (MetricsRecorder), populated by the /detect endpoint each time it runs
"""
from typing import Any, Dict

from app.detection.metrics_recorder import MetricsRecorder
from app.repositories.incident_repository import IncidentRepository
from app.services.log_search_service import LogSearchService


class MetricsService:
    def __init__(
        self,
        log_search_service: LogSearchService,
        incident_repository: IncidentRepository,
        metrics_recorder: MetricsRecorder,
    ) -> None:
        self.log_search_service = log_search_service
        self.incident_repository = incident_repository
        self.metrics_recorder = metrics_recorder

    def get_metrics(self) -> Dict[str, Any]:
        log_stats = self.log_search_service.get_statistics()
        incident_stats = self.incident_repository.get_statistics()

        return {
            "total_logs": log_stats.get("total_logs", 0),
            "total_detections": self.metrics_recorder.get_total_detections_found(),
            "total_incidents": incident_stats["total_incidents"],
            "severity_distribution": incident_stats["by_severity"],
            "detection_latency": {
                "average_ms": self.metrics_recorder.get_average_latency_ms(),
                "last_ms": self.metrics_recorder.get_last_latency_ms(),
                "total_detect_runs": self.metrics_recorder.get_total_detect_runs(),
            },
            "average_response_time_seconds": self.incident_repository.get_average_response_time_seconds(),
        }