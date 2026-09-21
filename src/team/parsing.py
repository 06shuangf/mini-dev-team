"""Helpers shared by agent nodes: JSON extraction and fenced-code cleanup."""

from __future__ import annotations

import json
import re


def strip_code_fence(text: str) -> str:
    """Remove a leading ```/```python fence if the model added one anyway."""
    fenced = re.search(r"```(?:python|json)?\s*\n(.*?)```", text, re.DOTALL)
    if fenced:
        return fenced.group(1).strip()
    return text.strip()


def parse_json_object(text: str) -> dict:
    """Parse a JSON object from model output; tolerates surrounding prose/fences."""
    cleaned = strip_code_fence(text)
    try:
        value = json.loads(cleaned)
        if isinstance(value, dict):
            return value
    except json.JSONDecodeError:
        pass
    match = re.search(r"\{.*\}", cleaned, re.DOTALL)
    if match:
        value = json.loads(match.group(0))
        if isinstance(value, dict):
            return value
    raise ValueError(f"model did not return a JSON object: {text[:200]!r}")
