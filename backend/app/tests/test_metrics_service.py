"""Tests for MetricsService — uses fake stand-ins for LogSearchService
and IncidentRepository (no OpenSearch/DB needed), plus a real
MetricsRecorder to verify actual accumulation behavior."""
from app.detection.metrics_recorder import MetricsRecorder
from app.services.metrics_service import MetricsService


class FakeLogSearchService:
    def get_statistics(self, index_type=None):
        return {"total_logs": 42, "by_severity": [], "by_day": [], "index_type": None}


class FakeIncidentRepository:
    def get_statistics(self):
        return {
            "total_incidents": 7,
            "by_severity": [{"severity": "critical", "count": 2}, {"severity": "high", "count": 5}],
            "by_status": [],
            "by_threat_type": [],
        }

    def get_average_response_time_seconds(self):
        return 3600.5


def test_metrics_combines_all_three_sources():
    recorder = MetricsRecorder()
    recorder.record_detection_run(logs_scanned=42, detections_found=3, latency_ms=120.0)

    service = MetricsService(FakeLogSearchService(), FakeIncidentRepository(), recorder)
    metrics = service.get_metrics()

    assert metrics["total_logs"] == 42
    assert metrics["total_detections"] == 3
    assert metrics["total_incidents"] == 7
    assert len(metrics["severity_distribution"]) == 2
    assert metrics["detection_latency"]["average_ms"] == 120.0
    assert metrics["detection_latency"]["total_detect_runs"] == 1
    assert metrics["average_response_time_seconds"] == 3600.5


def test_metrics_with_no_detection_runs_yet():
    recorder = MetricsRecorder()
    service = MetricsService(FakeLogSearchService(), FakeIncidentRepository(), recorder)
    metrics = service.get_metrics()

    assert metrics["total_detections"] == 0
    assert metrics["detection_latency"]["average_ms"] is None
    assert metrics["detection_latency"]["last_ms"] is None
    assert metrics["detection_latency"]["total_detect_runs"] == 0


def test_metrics_reflects_multiple_detection_runs():
    recorder = MetricsRecorder()
    recorder.record_detection_run(logs_scanned=10, detections_found=1, latency_ms=100.0)
    recorder.record_detection_run(logs_scanned=15, detections_found=2, latency_ms=200.0)

    service = MetricsService(FakeLogSearchService(), FakeIncidentRepository(), recorder)
    metrics = service.get_metrics()

    assert metrics["total_detections"] == 3
    assert metrics["detection_latency"]["average_ms"] == 150.0
    assert metrics["detection_latency"]["total_detect_runs"] == 2