"""Base parser interface.

Each concrete parser (CSV, JSON, future formats) implements `parse()`,
turning raw file bytes into an iterator of plain dicts — one per log
entry, with whatever field names the source file used. Field-name
mapping into the *common* schema happens later, in
app.services.log_normalizer_service, which is deliberately kept separate
from parsing (Single Responsibility: a parser's only job is "read this
file format," not "understand log semantics").
"""
from abc import ABC, abstractmethod
from typing import Any, Dict, Iterator


class LogParser(ABC):
    """Strategy interface implemented by each supported file format."""

    #: Maximum number of rows a single parser will yield — protects
    #: against pathological files exhausting memory; enforced in the
    #: Upload Service (Module 4), not here, so parsers stay simple.
    format_name: str = "unknown"

    @abstractmethod
    def parse(self, raw_bytes: bytes) -> Iterator[Dict[str, Any]]:
        """Yield one dict per log entry found in the file. Must raise
        app.exceptions.custom_exceptions.LogParsingError (not a bare
        exception) on malformed content, so callers get a consistent,
        typed error to handle."""
        raise NotImplementedError