"""
LLM reply helpers
-----------------
Models do not always answer with bare JSON: they may add a sentence before it,
wrap it in a ```json fence, or both. extract_json() copes with all of those.
"""

import json
import re


def extract_json(text: str):
    """
    Parse the first JSON object or array found in `text`.
    Raises ValueError if there is none.
    """
    cleaned = (text or "").strip()
    try:
        return json.loads(cleaned, strict=False)
    except ValueError:
        pass

    # Try from the earliest opening bracket, closing at the matching last bracket.
    starts = [i for i in (cleaned.find("{"), cleaned.find("[")) if i != -1]
    for start in sorted(starts):
        closer = "}" if cleaned[start] == "{" else "]"
        end = cleaned.rfind(closer)
        if end > start:
            try:
                return json.loads(cleaned[start:end + 1], strict=False)
            except ValueError:
                continue
    raise ValueError("No JSON found in model reply")


def find_file_paths(text: str):
    """Last-resort fallback: pull things that look like source file paths out of text."""
    seen = []
    for match in re.findall(r"[\w./-]+\.(?:py|js|jsx|ts|tsx)\b", text or ""):
        if match not in seen:
            seen.append(match)
    return seen
