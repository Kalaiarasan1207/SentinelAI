"""Tests for MetricsRecorder — pure in-memory logic, no dependencies."""
from app.detection.metrics_recorder import MetricsRecorder


def test_initial_state_is_empty():
    recorder = MetricsRecorder()
    assert recorder.get_total_detect_runs() == 0
    assert recorder.get_total_logs_scanned() == 0
    assert recorder.get_total_detections_found() == 0
    assert recorder.get_average_latency_ms() is None
    assert recorder.get_last_latency_ms() is None


def test_record_detection_run_accumulates_counts():
    recorder = MetricsRecorder()
    recorder.record_detection_run(logs_scanned=10, detections_found=2, latency_ms=50.0)
    recorder.record_detection_run(logs_scanned=20, detections_found=3, latency_ms=150.0)

    assert recorder.get_total_detect_runs() == 2
    assert recorder.get_total_logs_scanned() == 30
    assert recorder.get_total_detections_found() == 5


def test_average_latency_is_computed_correctly():
    recorder = MetricsRecorder()
    recorder.record_detection_run(logs_scanned=1, detections_found=0, latency_ms=50.0)
    recorder.record_detection_run(logs_scanned=1, detections_found=0, latency_ms=150.0)
    assert recorder.get_average_latency_ms() == 100.0


def test_last_latency_is_most_recent():
    recorder = MetricsRecorder()
    recorder.record_detection_run(logs_scanned=1, detections_found=0, latency_ms=50.0)
    recorder.record_detection_run(logs_scanned=1, detections_found=0, latency_ms=150.0)
    assert recorder.get_last_latency_ms() == 150.0


def test_reset_clears_all_state():
    recorder = MetricsRecorder()
    recorder.record_detection_run(logs_scanned=1, detections_found=1, latency_ms=10.0)
    recorder.reset()

    assert recorder.get_total_detect_runs() == 0
    assert recorder.get_total_logs_scanned() == 0
    assert recorder.get_total_detections_found() == 0
    assert recorder.get_average_latency_ms() is None


def test_rolling_window_caps_latency_samples():
    recorder = MetricsRecorder(latency_window_size=3)
    for i in range(5):
        recorder.record_detection_run(logs_scanned=1, detections_found=0, latency_ms=float(i))

    # Window only keeps the last 3 latencies: [2, 3, 4] -> avg = 3.0
    assert recorder.get_average_latency_ms() == 3.0


def test_rolling_window_does_not_affect_cumulative_counters():
    recorder = MetricsRecorder(latency_window_size=3)
    for i in range(5):
        recorder.record_detection_run(logs_scanned=1, detections_found=1, latency_ms=float(i))

    assert recorder.get_total_detect_runs() == 5
    assert recorder.get_total_logs_scanned() == 5
    assert recorder.get_total_detections_found() == 5