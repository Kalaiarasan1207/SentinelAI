"""CSV log parser.

Uses the stdlib `csv` module (via DictReader) rather than pandas — this
keeps the dependency footprint minimal for something as simple as
"read rows, yield dicts," and avoids pulling in a heavy dependency for a
task that doesn't need it.
"""
import csv
import io
from typing import Any, Dict, Iterator

from app.exceptions.custom_exceptions import LogParsingError
from app.logging.logger import get_logger
from app.services.parsers.base import LogParser

logger = get_logger(__name__)


class CSVLogParser(LogParser):
    format_name = "csv"

    def parse(self, raw_bytes: bytes) -> Iterator[Dict[str, Any]]:
        try:
            text = raw_bytes.decode("utf-8-sig")  # handles BOM from Excel-exported CSVs
        except UnicodeDecodeError as exc:
            raise LogParsingError(
                "CSV file is not valid UTF-8 text and could not be decoded"
            ) from exc

        buffer = io.StringIO(text)

        try:
            reader = csv.DictReader(buffer)
            if reader.fieldnames is None:
                raise LogParsingError("CSV file has no header row")

            fieldnames = [name.strip() for name in reader.fieldnames if name]
            if not fieldnames:
                raise LogParsingError("CSV file has no usable column headers")

            row_count = 0
            for row_number, row in enumerate(reader, start=2):  # header is line 1
                if row is None:
                    continue
                cleaned_row = {
                    (key.strip() if key else key): (value.strip() if isinstance(value, str) else value)
                    for key, value in row.items()
                    if key is not None
                }
                row_count += 1
                yield cleaned_row

            if row_count == 0:
                logger.warning("CSV file parsed with header only, no data rows found")

        except csv.Error as exc:
            raise LogParsingError(f"Malformed CSV content: {exc}") from exc