"""Request logging middleware.

Logs every inbound request/outbound response with a correlation ID
(propagated via the `X-Correlation-ID` response header) so a single
request can be traced across log lines — and, in later sprints, across
an entire LangGraph agent run.
"""
import time
import uuid

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

from app.logging.logger import get_logger

logger = get_logger("sentinelai.request")


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        correlation_id = request.headers.get("X-Correlation-ID", str(uuid.uuid4()))
        start_time = time.perf_counter()

        logger.info(
            "Request started: %s %s [correlation_id=%s]",
            request.method,
            request.url.path,
            correlation_id,
        )

        response = await call_next(request)

        duration_ms = (time.perf_counter() - start_time) * 1000
        response.headers["X-Correlation-ID"] = correlation_id
        logger.info(
            "Request completed: %s %s -> %s (%.2fms) [correlation_id=%s]",
            request.method,
            request.url.path,
            response.status_code,
            duration_ms,
            correlation_id,
        )
        return response
