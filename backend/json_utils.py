"""Robust JSON extraction from LLM output that may contain markdown fences,
explanatory text, or multiple code blocks."""

import json
import re


def extract_json(text: str) -> dict | list | None:
    """Try hard to pull a single JSON object/array out of *text*.

    Strategy (in order):
    1. Strip markdown ```json ... ``` fences and try json.loads.
    2. Regex-find the outermost { ... } or [ ... ] and parse.
    3. Iteratively shrink from the end to handle "Extra data" errors.
    4. Return None if nothing works.
    """
    if not text or not text.strip():
        return None

    cleaned = _strip_fences(text).strip()

    result = _try_parse(cleaned)
    if result is not None:
        return result

    for pattern in (
        r"(\{[\s\S]*\})",
        r"(\[[\s\S]*\])",
    ):
        match = re.search(pattern, text)
        if match:
            candidate = match.group(1)
            result = _try_parse(candidate)
            if result is not None:
                return result
            result = _shrink_parse(candidate)
            if result is not None:
                return result

    return None


def _strip_fences(text: str) -> str:
    """Remove markdown code fences (```json ... ``` or ``` ... ```)."""
    return re.sub(r"```(?:json)?\s*\n?", "", text).strip().rstrip("`")


def _try_parse(text: str) -> dict | list | None:
    try:
        return json.loads(text)
    except (json.JSONDecodeError, ValueError):
        return None


def _shrink_parse(text: str) -> dict | list | None:
    """Handle 'Extra data' by finding the end of the first complete object."""
    decoder = json.JSONDecoder()
    try:
        obj, _ = decoder.raw_decode(text.lstrip())
        return obj
    except (json.JSONDecodeError, ValueError):
        return None


def safe_str(value: object) -> str:
    """Convert any value to a string suitable for joining into a prompt."""
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        return json.dumps(value, indent=2, ensure_ascii=False)
    return str(value)
