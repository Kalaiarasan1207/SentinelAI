"""Global exception handlers, registered on the FastAPI app in app.main.

Ensures a single, consistent JSON error envelope is returned for every
error path in the API:

    { "detail": "...", "error_code": "...", "path": "..." }

No stack traces are ever leaked to the client; full tracebacks go to logs.
"""
from fastapi import Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.exceptions.custom_exceptions import (
    AuthenticationError,
    AuthorizationError,
    ConflictError,
    FileTooLargeError,
    LogParsingError,
    NotFoundError,
    SentinelAIError,
    UnsupportedFileFormatError,
    ValidationError,
)
from app.logging.logger import get_logger

logger = get_logger(__name__)

_ERROR_STATUS_MAP = {
    NotFoundError: status.HTTP_404_NOT_FOUND,
    AuthenticationError: status.HTTP_401_UNAUTHORIZED,
    AuthorizationError: status.HTTP_403_FORBIDDEN,
    ValidationError: status.HTTP_422_UNPROCESSABLE_ENTITY,
    ConflictError: status.HTTP_409_CONFLICT,
    UnsupportedFileFormatError: status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
    FileTooLargeError: status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
    LogParsingError: status.HTTP_422_UNPROCESSABLE_ENTITY,
}


def _error_envelope(detail: str, error_code: str, path: str) -> dict:
    return {"detail": detail, "error_code": error_code, "path": path}


async def sentinelai_exception_handler(request: Request, exc: SentinelAIError) -> JSONResponse:
    status_code = _ERROR_STATUS_MAP.get(type(exc), status.HTTP_400_BAD_REQUEST)
    logger.warning(
        "Handled application error: %s (%s) at %s",
        exc.message,
        exc.error_code,
        request.url.path,
    )
    return JSONResponse(
        status_code=status_code,
        content=_error_envelope(exc.message, exc.error_code, str(request.url.path)),
    )


async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    logger.info("Request validation failed at %s: %s", request.url.path, exc.errors())
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "detail": "Request validation failed",
            "error_code": "VALIDATION_ERROR",
            "path": str(request.url.path),
            "errors": exc.errors(),
        },
    )


async def http_exception_handler(
    request: Request, exc: StarletteHTTPException
) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content=_error_envelope(str(exc.detail), "HTTP_ERROR", str(request.url.path)),
    )


async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.error("Unhandled exception at %s: %s", request.url.path, exc, exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=_error_envelope(
            "An unexpected error occurred", "INTERNAL_SERVER_ERROR", str(request.url.path)
        ),
    )


def register_exception_handlers(app) -> None:
    """Attach all global exception handlers to the FastAPI app instance."""
    app.add_exception_handler(SentinelAIError, sentinelai_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(Exception, unhandled_exception_handler)