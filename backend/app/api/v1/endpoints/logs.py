"""Log management REST endpoints.

Route ordering matters here: static paths (/logs/search, /logs/statistics,
/logs/upload, /logs/reindex) are declared before the dynamic /logs/{log_id}
path, so FastAPI doesn't mistake "search"/"statistics" for a log_id.
"""
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status

from app.dependencies.auth import get_current_user, require_role
from app.dependencies.services import get_log_search_service, get_log_upload_service
from app.exceptions.custom_exceptions import NotFoundError
from app.schemas.auth import TokenPayload
from app.schemas.log_entry import LogEntryResponse, LogListResponse, LogStatisticsResponse, ReindexResponse
from app.schemas.log_upload import LogUploadRead
from app.services.log_search_service import LogSearchService
from app.services.log_upload_service import LogUploadService

router = APIRouter()


def _safe_user_uuid(subject: str) -> Optional[UUID]:
    """Best-effort conversion of the JWT subject to a UUID. Returns None
    for the Sprint-1 mock-admin subject ('mock-admin'), which isn't a
    real user row, rather than raising."""
    try:
        return UUID(subject)
    except (ValueError, AttributeError, TypeError):
        return None


@router.post(
    "/logs/upload",
    response_model=LogUploadRead,
    status_code=status.HTTP_201_CREATED,
    tags=["Logs"],
)
async def upload_log_file(
    file: UploadFile = File(...),
    index_type: str = Form(...),
    current_user: TokenPayload = Depends(get_current_user),
    log_upload_service: LogUploadService = Depends(get_log_upload_service),
) -> LogUploadRead:
    """Upload a CSV or JSON/NDJSON log file for parsing, normalization,
    and indexing into OpenSearch."""
    file_bytes = await file.read()
    upload = log_upload_service.process_upload(
        filename=file.filename or "unnamed_upload",
        file_bytes=file_bytes,
        index_type=index_type,
        uploaded_by=_safe_user_uuid(current_user.sub),
    )
    return LogUploadRead.model_validate(upload)


@router.post("/logs/reindex", response_model=ReindexResponse, tags=["Logs"])
def reindex_logs(
    current_user: TokenPayload = Depends(require_role("admin")),
) -> ReindexResponse:
    """Recreate any missing OpenSearch indices (idempotent). Admin-only."""
    from app.search.init_indices import initialize_indices

    result = initialize_indices()
    return ReindexResponse(result=result)


@router.get("/logs/search", response_model=LogListResponse, tags=["Logs"])
def search_logs(
    q: str = Query(..., min_length=1, description="Free-text search query"),
    index_type: Optional[str] = Query(None),
    severity: Optional[str] = Query(None),
    source_ip: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=200),
    current_user: TokenPayload = Depends(get_current_user),
    log_search_service: LogSearchService = Depends(get_log_search_service),
) -> LogListResponse:
    """Full-text search across log messages, usernames, hostnames, and event types."""
    total, items = log_search_service.search_logs(
        query=q,
        index_type=index_type,
        severity=severity,
        source_ip=source_ip,
        page=page,
        page_size=page_size,
    )
    return LogListResponse(items=items, total=total, page=page, page_size=page_size)


@router.get("/logs/statistics", response_model=LogStatisticsResponse, tags=["Logs"])
def get_log_statistics(
    index_type: Optional[str] = Query(None),
    current_user: TokenPayload = Depends(get_current_user),
    log_search_service: LogSearchService = Depends(get_log_search_service),
) -> LogStatisticsResponse:
    """Aggregate counts by severity and by day, for dashboard statistics cards."""
    stats = log_search_service.get_statistics(index_type=index_type)
    return LogStatisticsResponse(**stats)


@router.get("/logs", response_model=LogListResponse, tags=["Logs"])
def list_logs(
    index_type: Optional[str] = Query(None),
    severity: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=200),
    current_user: TokenPayload = Depends(get_current_user),
    log_search_service: LogSearchService = Depends(get_log_search_service),
) -> LogListResponse:
    """List log entries (no search query), newest first — powers the Log Explorer table."""
    total, items = log_search_service.search_logs(
        query=None,
        index_type=index_type,
        severity=severity,
        page=page,
        page_size=page_size,
    )
    return LogListResponse(items=items, total=total, page=page, page_size=page_size)


@router.get("/logs/{log_id}", response_model=LogEntryResponse, tags=["Logs"])
def get_log_entry(
    log_id: str,
    index_type: Optional[str] = Query(
        None, description="Narrows the lookup to a single index; recommended for performance"
    ),
    current_user: TokenPayload = Depends(get_current_user),
    log_search_service: LogSearchService = Depends(get_log_search_service),
) -> LogEntryResponse:
    """Retrieve a single log entry by its log_id — powers the detail drawer."""
    entry = log_search_service.get_log_by_id(log_id, index_type=index_type)
    if entry is None:
        raise NotFoundError(f"Log entry '{log_id}' not found")
    return LogEntryResponse(**entry)


@router.delete("/logs/{log_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Logs"])
def delete_log_entry(
    log_id: str,
    index_type: Optional[str] = Query(
        None, description="Narrows the deletion to a single index; recommended for performance"
    ),
    current_user: TokenPayload = Depends(require_role("admin", "analyst")),
    log_search_service: LogSearchService = Depends(get_log_search_service),
) -> None:
    """Delete a single log entry."""
    deleted = log_search_service.delete_log(log_id, index_type=index_type)
    if not deleted:
        raise NotFoundError(f"Log entry '{log_id}' not found")
    return None