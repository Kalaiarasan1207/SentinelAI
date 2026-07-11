"""Tests for CSVLogParser."""
import pytest

from app.exceptions.custom_exceptions import LogParsingError
from app.services.parsers.csv_parser import CSVLogParser


def test_parses_simple_csv_into_dicts():
    content = b"src_ip,dst_ip,message\n192.168.1.1,10.0.0.5,login failed\n"
    rows = list(CSVLogParser().parse(content))
    assert len(rows) == 1
    assert rows[0]["src_ip"] == "192.168.1.1"
    assert rows[0]["message"] == "login failed"


def test_parses_multiple_rows():
    content = b"user,action\nalice,login\nbob,logout\n"
    rows = list(CSVLogParser().parse(content))
    assert len(rows) == 2
    assert rows[0]["user"] == "alice"
    assert rows[1]["action"] == "logout"


def test_handles_utf8_bom():
    content = "\ufeffuser,action\nalice,login\n".encode("utf-8")
    rows = list(CSVLogParser().parse(content))
    assert "user" in rows[0]
    assert rows[0]["user"] == "alice"


def test_raises_on_empty_file():
    content = b""
    with pytest.raises(LogParsingError):
        list(CSVLogParser().parse(content))


def test_raises_on_invalid_utf8():
    content = b"\xff\xfe\x00\x01invalid"
    with pytest.raises(LogParsingError):
        list(CSVLogParser().parse(content))