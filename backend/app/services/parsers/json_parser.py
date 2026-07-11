"""JSON log parser.

Supports two common shapes, auto-detected:
  1. A single JSON array of objects: [{...}, {...}, ...]
  2. Newline-delimited JSON (NDJSON) — one JSON object per line, which is
     the more common export format for large log files since it can be
     streamed/appended without rewriting the whole file.
"""
import json
from typing import Any, Dict, Iterator

from app.exceptions.custom_exceptions import LogParsingError
from app.logging.logger import get_logger
from app.services.parsers.base import LogParser

logger = get_logger(__name__)


class JSONLogParser(LogParser):
    format_name = "json"

    def parse(self, raw_bytes: bytes) -> Iterator[Dict[str, Any]]:
        try:
            text = raw_bytes.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise LogParsingError(
                "JSON file is not valid UTF-8 text and could not be decoded"
            ) from exc

        stripped = text.strip()
        if not stripped:
            raise LogParsingError("JSON file is empty")

        if stripped.startswith("["):
            yield from self._parse_json_array(stripped)
        else:
            yield from self._parse_ndjson(stripped)

    def _parse_json_array(self, text: str) -> Iterator[Dict[str, Any]]:
        try:
            data = json.loads(text)
        except json.JSONDecodeError as exc:
            raise LogParsingError(f"Invalid JSON array: {exc}") from exc

        if not isinstance(data, list):
            raise LogParsingError("Top-level JSON value must be an array of log objects")

        for index, entry in enumerate(data):
            if not isinstance(entry, dict):
                raise LogParsingError(
                    f"Entry at index {index} is not a JSON object (found {type(entry).__name__})"
                )
            yield entry

    def _parse_ndjson(self, text: str) -> Iterator[Dict[str, Any]]:
        row_count = 0
        for line_number, line in enumerate(text.splitlines(), start=1):
            line = line.strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
            except json.JSONDecodeError as exc:
                raise LogParsingError(
                    f"Invalid JSON on line {line_number}: {exc}"
                ) from exc

            if not isinstance(entry, dict):
                raise LogParsingError(
                    f"Line {line_number} is not a JSON object (found {type(entry).__name__})"
                )
            row_count += 1
            yield entry

        if row_count == 0:
            raise LogParsingError("No valid JSON objects found in file")