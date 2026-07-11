"""Parser factory — selects the correct LogParser strategy by file format.

Kept as a simple function (not a class) since there's no state to manage;
this is the one place new formats get registered as the platform grows.
"""
from app.exceptions.custom_exceptions import UnsupportedFileFormatError
from app.services.parsers.base import LogParser
from app.services.parsers.csv_parser import CSVLogParser
from app.services.parsers.json_parser import JSONLogParser

_SUPPORTED_EXTENSIONS = {"csv", "json", "ndjson", "log"}

_PARSER_REGISTRY = {
    "csv": CSVLogParser,
    "json": JSONLogParser,
    "ndjson": JSONLogParser,
}


def get_parser_for_format(file_format: str) -> LogParser:
    """
    Return a parser instance for the given format string (typically the
    file extension, lowercased, without the leading dot).
    """
    normalized = file_format.lower().lstrip(".")

    if normalized == "log":
        # Plain ".log" files are treated as NDJSON if their content looks
        # like JSON, otherwise the normalizer will reject unrecognized rows.
        normalized = "json"

    parser_cls = _PARSER_REGISTRY.get(normalized)
    if parser_cls is None:
        raise UnsupportedFileFormatError(
            f"Unsupported file format '{file_format}'. Supported formats: "
            f"{', '.join(sorted(_SUPPORTED_EXTENSIONS))}"
        )
    return parser_cls()


def is_supported_format(file_format: str) -> bool:
    return file_format.lower().lstrip(".") in _SUPPORTED_EXTENSIONS