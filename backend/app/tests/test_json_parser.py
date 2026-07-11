"""Tests for JSONLogParser."""
import pytest

from app.exceptions.custom_exceptions import LogParsingError
from app.services.parsers.json_parser import JSONLogParser


def test_parses_json_array():
    content = b'[{"user": "alice", "action": "login"}, {"user": "bob", "action": "logout"}]'
    rows = list(JSONLogParser().parse(content))
    assert len(rows) == 2
    assert rows[0]["user"] == "alice"
    assert rows[1]["action"] == "logout"


def test_parses_ndjson():
    content = b'{"user": "alice"}\n{"user": "bob"}\n'
    rows = list(JSONLogParser().parse(content))
    assert len(rows) == 2
    assert rows[0]["user"] == "alice"
    assert rows[1]["user"] == "bob"


def test_skips_blank_lines_in_ndjson():
    content = b'{"user": "alice"}\n\n{"user": "bob"}\n'
    rows = list(JSONLogParser().parse(content))
    assert len(rows) == 2


def test_raises_on_empty_file():
    with pytest.raises(LogParsingError):
        list(JSONLogParser().parse(b""))


def test_raises_on_malformed_json_array():
    content = b'[{"user": "alice"}, {invalid}]'
    with pytest.raises(LogParsingError):
        list(JSONLogParser().parse(content))


def test_raises_on_non_object_array_entries():
    content = b'["just", "strings"]'
    with pytest.raises(LogParsingError):
        list(JSONLogParser().parse(content))


def test_raises_on_malformed_ndjson_line():
    content = b'{"user": "alice"}\n{not valid json}\n'
    with pytest.raises(LogParsingError):
        list(JSONLogParser().parse(content))