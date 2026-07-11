"""Log upload service — the orchestration layer tying together the
parsers (Module 3), OpenSearch indexing (Module 1), and upload metadata
tracking (Module 2).

This is intentionally the *only* place that knows the full upload
pipeline end-to-end; the REST endpoint (Module 5) will be a thin wrapper
that just extracts the file bytes and calls `process_upload`.
"""
from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

from app.config.settings import get_settings
from app.exceptions.custom_exceptions import (
    FileTooLargeError,
    LogParsingError,
    UnsupportedFileFormatError,
    ValidationError,
)
from app.logging.logger import get_logger
from app.models.log_upload import LogUpload, LogUploadStatus
from app.repositories.log_upload_repository import LogUploadRepository
from app.search.index_definitions import LogIndexType, index_name
from app.search.opensearch_client import bulk_index_documents
from app.services.log_normalizer_service import normalize_log_entry
from app.services.parsers.parser_factory import get_parser_for_format, is_supported_format

settings = get_settings()
logger = get_logger(__name__)


class LogUploadService:
    def __init__(self, log_upload_repository: LogUploadRepository) -> None:
        self.log_upload_repository = log_upload_repository

    def _validate_file(self, filename: str, file_size_bytes: int) -> str:
        """Validate extension and size; return the normalized file format."""
        extension = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""

        if not extension or not is_supported_format(extension):
            raise UnsupportedFileFormatError(
                f"File '{filename}' has an unsupported extension. "
                f"Allowed: {', '.join(settings.ALLOWED_UPLOAD_EXTENSIONS)}"
            )

        max_bytes = settings.MAX_UPLOAD_FILE_SIZE_MB * 1024 * 1024
        if file_size_bytes > max_bytes:
            raise FileTooLargeError(
                f"File '{filename}' is {file_size_bytes} bytes, exceeding the "
                f"{settings.MAX_UPLOAD_FILE_SIZE_MB}MB limit"
            )
        if file_size_bytes == 0:
            raise ValidationError(f"File '{filename}' is empty")

        return extension

    def _validate_index_type(self, index_type: str) -> LogIndexType:
        try:
            return LogIndexType(index_type)
        except ValueError as exc:
            valid_values = ", ".join(t.value for t in LogIndexType)
            raise ValidationError(
                f"Invalid index_type '{index_type}'. Must be one of: {valid_values}"
            ) from exc

    def process_upload(
        self,
        *,
        filename: str,
        file_bytes: bytes,
        index_type: str,
        uploaded_by: Optional[UUID] = None,
    ) -> LogUpload:
        """
        Run the full upload pipeline: validate -> parse -> normalize ->
        bulk index -> record outcome. Always returns the final LogUpload
        record (whether the outcome was success, partial success, or
        failure) rather than raising for row-level issues — only
        validation errors (bad format/size) and total pipeline failures
        raise exceptions.
        """
        file_format = self._validate_file(filename, len(file_bytes))
        index_type_enum = self._validate_index_type(index_type)

        upload = LogUpload(
            filename=filename,
            file_size_bytes=len(file_bytes),
            file_format=file_format,
            index_type=index_type_enum.value,
            status=LogUploadStatus.PENDING,
            uploaded_by=uploaded_by,
            uploaded_at=datetime.now(timezone.utc),
        )
        upload = self.log_upload_repository.create(upload)
        logger.info("Created log upload record %s for file '%s'", upload.id, filename)

        try:
            upload = self.log_upload_repository.update_status(
                upload, status=LogUploadStatus.PROCESSING
            )

            parser = get_parser_for_format(file_format)
            normalized_docs = []
            total_rows = 0
            failed_rows = 0

            for raw_entry in parser.parse(file_bytes):
                total_rows += 1
                try:
                    normalized = normalize_log_entry(
                        raw_entry,
                        upload_id=str(upload.id),
                        source_file=filename,
                        source_format=file_format,
                    )
                    normalized_docs.append(normalized)
                except Exception as exc:  # noqa: BLE001 - one bad row shouldn't fail the batch
                    failed_rows += 1
                    logger.warning(
                        "Skipping row %d in '%s' due to normalization error: %s",
                        total_rows,
                        filename,
                        exc,
                    )

            target_index = index_name(index_type_enum)
            indexed_count, bulk_errors = bulk_index_documents(target_index, normalized_docs)
            failed_rows += len(bulk_errors)

            if bulk_errors:
                logger.warning(
                    "%d document(s) failed to index into %s for upload %s",
                    len(bulk_errors),
                    target_index,
                    upload.id,
                )

            if total_rows == 0:
                final_status = LogUploadStatus.FAILED
                error_message = "No log entries were found in the uploaded file"
            elif indexed_count == 0:
                final_status = LogUploadStatus.FAILED
                error_message = "No documents could be indexed (OpenSearch may be unavailable)"
            elif failed_rows > 0:
                final_status = LogUploadStatus.COMPLETED
                error_message = f"{failed_rows} of {total_rows} row(s) failed to process"
            else:
                final_status = LogUploadStatus.COMPLETED
                error_message = None

            upload = self.log_upload_repository.update_status(
                upload,
                status=final_status,
                total_records=total_rows,
                indexed_records=indexed_count,
                failed_records=failed_rows,
                error_message=error_message,
                completed_at=datetime.now(timezone.utc),
            )
            logger.info(
                "Upload %s finished: status=%s total=%d indexed=%d failed=%d",
                upload.id,
                final_status,
                total_rows,
                indexed_count,
                failed_rows,
            )
            return upload

        except LogParsingError as exc:
            self.log_upload_repository.update_status(
                upload,
                status=LogUploadStatus.FAILED,
                error_message=str(exc),
                completed_at=datetime.now(timezone.utc),
            )
            raise
        except Exception as exc:  # noqa: BLE001 - ensure failure is always recorded
            logger.error(
                "Unexpected error processing upload '%s': %s", filename, exc, exc_info=True
            )
            self.log_upload_repository.update_status(
                upload,
                status=LogUploadStatus.FAILED,
                error_message="An internal error occurred while processing this upload",
                completed_at=datetime.now(timezone.utc),
            )
            raise