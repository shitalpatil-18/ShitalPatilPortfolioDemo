"""Unit tests for utils/json_utils.py — the markdown-fence stripper."""

import pytest
from utils.json_utils import strip_markdown_json, parse_json_safe


# ---------------------------------------------------------------------------
# strip_markdown_json
# ---------------------------------------------------------------------------

def test_strips_json_fenced_block():
    raw = "```json\n{\"key\": \"value\"}\n```"
    assert strip_markdown_json(raw) == '{"key": "value"}'


def test_strips_plain_fenced_block():
    raw = "```\n[1, 2, 3]\n```"
    assert strip_markdown_json(raw) == "[1, 2, 3]"


def test_leaves_plain_json_unchanged():
    raw = '{"intent": "recipe"}'
    assert strip_markdown_json(raw) == raw


def test_leaves_plain_array_unchanged():
    raw = '[{"name": "Curry"}]'
    assert strip_markdown_json(raw) == raw


def test_strips_surrounding_whitespace():
    raw = "  ```json\n{\"a\": 1}\n```  "
    assert strip_markdown_json(raw) == '{"a": 1}'


def test_does_not_strip_partial_fence():
    raw = "```json\n{\"a\": 1}"   # missing closing fence
    result = strip_markdown_json(raw)
    # Should return the original (no match) rather than corrupt the JSON
    assert "{" in result


# ---------------------------------------------------------------------------
# parse_json_safe
# ---------------------------------------------------------------------------

def test_parses_plain_json_object():
    result = parse_json_safe('{"calories": 300}', fallback={})
    assert result == {"calories": 300}


def test_parses_plain_json_array():
    result = parse_json_safe('[{"name": "Curry"}]', fallback=[])
    assert result[0]["name"] == "Curry"


def test_parses_fenced_json_object():
    raw = "```json\n{\"calories\": 300}\n```"
    result = parse_json_safe(raw, fallback={})
    assert result == {"calories": 300}


def test_parses_fenced_json_array():
    raw = "```json\n[{\"name\": \"Soup\"}]\n```"
    result = parse_json_safe(raw, fallback=[])
    assert result[0]["name"] == "Soup"


def test_returns_fallback_on_invalid_json():
    result = parse_json_safe("This is not JSON", fallback={"error": True})
    assert result == {"error": True}


def test_returns_fallback_on_empty_string():
    result = parse_json_safe("", fallback=[])
    assert result == []


def test_returns_fallback_on_truncated_json():
    result = parse_json_safe('{"key": "val', fallback=None)
    assert result is None
