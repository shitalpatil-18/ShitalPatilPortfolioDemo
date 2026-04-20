"""
Utilities for safely parsing LLM JSON responses.

Claude occasionally wraps JSON in markdown code fences (```json ... ```)
despite system prompts that say "Respond ONLY with valid JSON".
strip_markdown_json removes those wrappers before parsing.
"""

import json
import re


def strip_markdown_json(text: str) -> str:
    """Remove ```json ... ``` or ``` ... ``` wrappers from LLM output."""
    text = text.strip()
    match = re.match(r"^```(?:json)?\s*([\s\S]*?)\s*```$", text)
    if match:
        return match.group(1).strip()
    return text


def parse_json_safe(text: str, fallback):
    """Parse LLM response as JSON, stripping markdown fences first.

    Returns `fallback` on any parse error instead of raising.
    """
    try:
        return json.loads(strip_markdown_json(text))
    except (json.JSONDecodeError, ValueError):
        return fallback
