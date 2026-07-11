"""Custom application exceptions.

Using typed exceptions (rather than raising raw HTTPException everywhere)
keeps business/service-layer code decoupled from FastAPI, and lets the
global exception handlers (see app.exceptions.handlers) translate them into
consistent HTTP responses at the boundary.
"""


class SentinelAIError(Exception):
    """Base class for all application-specific errors."""

    def __init__(self, message: str, error_code: str = "SENTINELAI_ERROR") -> None:
        self.message = message
        self.error_code = error_code
        super().__init__(message)


class NotFoundError(SentinelAIError):
    """Raised when a requested resource does not exist."""

    def __init__(self, message: str = "Resource not found") -> None:
        super().__init__(message, error_code="NOT_FOUND")


class AuthenticationError(SentinelAIError):
    """Raised when credentials are missing or invalid."""

    def __init__(self, message: str = "Authentication failed") -> None:
        super().__init__(message, error_code="AUTHENTICATION_FAILED")


class AuthorizationError(SentinelAIError):
    """Raised when an authenticated user lacks permission for an action."""

    def __init__(self, message: str = "Insufficient permissions") -> None:
        super().__init__(message, error_code="AUTHORIZATION_FAILED")


class ValidationError(SentinelAIError):
    """Raised for domain-level validation failures not caught by Pydantic."""

    def __init__(self, message: str = "Validation failed") -> None:
        super().__init__(message, error_code="VALIDATION_FAILED")


class ConflictError(SentinelAIError):
    """Raised when an operation conflicts with existing state (e.g. duplicate)."""

    def __init__(self, message: str = "Resource conflict") -> None:
        super().__init__(message, error_code="CONFLICT")


class UnsupportedFileFormatError(SentinelAIError):
    """Raised when an uploaded file's format/extension isn't supported."""

    def __init__(self, message: str = "Unsupported file format") -> None:
        super().__init__(message, error_code="UNSUPPORTED_FILE_FORMAT")


class FileTooLargeError(SentinelAIError):
    """Raised when an uploaded file exceeds the configured size limit."""

    def __init__(self, message: str = "File exceeds maximum allowed size") -> None:
        super().__init__(message, error_code="FILE_TOO_LARGE")


class LogParsingError(SentinelAIError):
    """Raised when a log file's content cannot be parsed (corrupt JSON,
    malformed CSV, missing required columns, etc.)."""

    def __init__(self, message: str = "Failed to parse log file") -> None:
        super().__init__(message, error_code="LOG_PARSING_ERROR")