"""Detection trigger endpoint.

This is where the whole Sprint 3 pipeline finally becomes reachable:
fetch recent normalized logs (Sprint 2's LogSearchService) -> run them
through the detection engine (Sigma + Isolation Forest, Modules 1/2/4)
-> generate incidents from any detections found (Module 6, which
internally uses Module 5's risk scoring). Each run's timing and counts
are recorded into the shared MetricsRecorder (Module 9) for the
/metrics endpoint to report on.
"""
import time

from app.dependencies.auth import require_role
from app.dependencies.services import (
    get_detection_service,
    get_incident_generation_service,
    get_log_search_service,
    get_metrics_recorder,
)
from app.detection.metrics_recorder import MetricsRecorder
from app.schemas.auth import TokenPayload
from app.schemas.detect import DetectRequest, DetectResponse
from app.schemas.incident import IncidentRead
from app.detection.detection_service import DetectionService
from app.services.incident_generation_service import IncidentGenerationService
from app.services.log_search_service import LogSearchService
from fastapi import APIRouter, Depends

router = APIRouter()


@router.post("/detect", response_model=DetectResponse, tags=["Detection"])
def run_detection(
    request: DetectRequest,
    current_user: TokenPayload = Depends(require_role("admin", "analyst")),
    log_search_service: LogSearchService = Depends(get_log_search_service),
    detection_service: DetectionService = Depends(get_detection_service),
    incident_generation_service: IncidentGenerationService = Depends(get_incident_generation_service),
    metrics_recorder: MetricsRecorder = Depends(get_metrics_recorder),
) -> DetectResponse:
    """
    Scan recent logs for threats: runs the Sigma rule engine and
    Isolation Forest anomaly detector against up to `limit` recent log
    entries (optionally restricted to one index), then automatically
    generates an Incident for every detection found. Idempotent — running
    this again over logs already scanned won't create duplicate incidents.
    """
    start_time = time.perf_counter()

    _, log_entries = log_search_service.search_logs(
        query=None, index_type=request.index_type, page=1, page_size=request.limit
    )

    log_entries_by_id = {entry["log_id"]: entry for entry in log_entries if entry.get("log_id")}

    detections = detection_service.run_detection_on_logs(log_entries)
    incidents = incident_generation_service.generate_incidents(detections, log_entries_by_id)

    latency_ms = (time.perf_counter() - start_time) * 1000
    metrics_recorder.record_detection_run(
        logs_scanned=len(log_entries),
        detections_found=len(detections),
        latency_ms=latency_ms,
    )

    return DetectResponse(
        logs_scanned=len(log_entries),
        detections_found=len(detections),
        incidents_created=len(incidents),
        incidents=[IncidentRead.model_validate(incident) for incident in incidents],
    )