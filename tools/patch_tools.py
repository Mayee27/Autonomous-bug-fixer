"""
Patch Tools
-----------
Lets the LLM fix a file by replacing a LINE RANGE instead of re-typing the
whole file.

Why: the old approach sent only the first few thousand characters of the file
to the model, asked for the COMPLETE file back, and wrote that to disk. For any
file longer than the prompt limit, that silently deleted everything after the
cut-off. Here the model only ever sees (and edits) a numbered window, and the
edit is applied to the full file on disk, so nothing outside the window can be
lost.
"""

import json
import re
import difflib

CONTEXT_LINES = 40      # extra lines shown above/below the suspected bug
MAX_WINDOW_LINES = 250  # hard cap on how much of the file goes into a prompt


def _parse_line_range(text: str, total: int):
    """'lines 45-52' -> (45, 52), clamped to the file. None if no numbers."""
    nums = [int(n) for n in re.findall(r"\d+", text or "")]
    if not nums:
        return None
    start, end = nums[0], nums[1] if len(nums) > 1 else nums[0]
    if end < start:
        start, end = end, start
    start = max(1, min(start, total))
    end = max(1, min(end, total))
    return start, end


def get_window(content: str, bug_line_numbers: str):
    """
    Choose the slice of the file to show the model.
    Returns (first_line, last_line, numbered_text), line numbers are 1-based.
    """
    lines = content.splitlines()
    total = max(len(lines), 1)
    rng = _parse_line_range(bug_line_numbers, total)

    if total <= MAX_WINDOW_LINES or rng is None:
        # Small file, or we don't know where the bug is: show the top of the file.
        lo, hi = 1, min(total, MAX_WINDOW_LINES)
    else:
        lo = max(1, rng[0] - CONTEXT_LINES)
        hi = min(total, rng[1] + CONTEXT_LINES)
        if hi - lo + 1 > MAX_WINDOW_LINES:
            hi = lo + MAX_WINDOW_LINES - 1

    numbered = "\n".join(f"{i:>5}: {lines[i - 1]}" for i in range(lo, min(hi, len(lines)) + 1))
    return lo, hi, numbered


def parse_patch_response(raw: str, window_lo: int, window_hi: int) -> dict:
    """
    Parse the model's JSON reply:
      {"start_line": int, "end_line": int, "replacement": str, "fix_explanation": str}
    Raises ValueError if it is malformed or edits outside the window it was shown.
    """
    first, last = raw.find("{"), raw.rfind("}")
    if first == -1 or last == -1:
        raise ValueError("Model reply did not contain a JSON object")
    data = json.loads(raw[first:last + 1], strict=False)

    try:
        start = int(data["start_line"])
        end = int(data["end_line"])
        replacement = data["replacement"]
    except (KeyError, TypeError, ValueError) as e:
        raise ValueError(f"Patch is missing a required field: {e}")

    if not isinstance(replacement, str):
        raise ValueError("'replacement' must be a string")
    if not (window_lo <= start <= end <= window_hi):
        raise ValueError(
            f"Patch lines {start}-{end} are outside the lines shown ({window_lo}-{window_hi})"
        )
    return {
        "start_line": start,
        "end_line": end,
        "replacement": replacement,
        "fix_explanation": str(data.get("fix_explanation", "")),
    }


def apply_line_patch(content: str, start: int, end: int, replacement: str) -> str:
    """Replace lines start..end (1-based, inclusive) of `content` with `replacement`."""
    lines = content.splitlines(keepends=True)
    if not (1 <= start <= end <= len(lines)):
        raise ValueError(f"Line range {start}-{end} is outside the file ({len(lines)} lines)")

    new_lines = replacement.splitlines(keepends=True)
    # Keep the file's line-ending style at the join point.
    if new_lines and not new_lines[-1].endswith("\n") and lines[end - 1].endswith("\n"):
        new_lines[-1] += "\n"
    return "".join(lines[:start - 1] + new_lines + lines[end:])


def make_diff(original: str, modified: str, filename: str, max_chars: int = 3000) -> str:
    """Unified diff, used to show the model what its previous attempt changed."""
    diff = "".join(difflib.unified_diff(
        original.splitlines(keepends=True),
        modified.splitlines(keepends=True),
        fromfile=f"a/{filename}",
        tofile=f"b/{filename}",
    ))
    return diff[:max_chars] or "(no changes)"
