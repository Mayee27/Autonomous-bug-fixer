import json

import pytest

from tools.patch_tools import (
    MAX_WINDOW_LINES,
    apply_line_patch,
    get_window,
    make_diff,
    parse_patch_response,
)


def _big_file(functions=300):
    """600 lines, ~15k chars: well past the old 4000-char prompt limit."""
    return "".join(f"def f{i}():\n    return {i}\n" for i in range(functions))


def test_window_centres_on_bug_with_context():
    lo, hi, text = get_window(_big_file(), "lines 401-402")
    assert (lo, hi) == (361, 442)
    assert "  402:     return 200" in text


def test_window_small_file_shows_everything():
    lo, hi, _ = get_window("a\nb\nc\n", "lines 2-2")
    assert (lo, hi) == (1, 3)


def test_window_unknown_location_shows_top_of_big_file():
    lo, hi, _ = get_window(_big_file(), "unknown")
    assert (lo, hi) == (1, MAX_WINDOW_LINES)


def test_window_clamps_line_numbers_past_end_of_file():
    lo, hi, _ = get_window(_big_file(), "lines 9000-9005")
    assert hi == 600 and lo >= 1


def test_large_file_fix_changes_one_line_and_loses_nothing():
    original = _big_file()
    lo, hi, _ = get_window(original, "lines 401-402")
    reply = json.dumps({
        "start_line": 402, "end_line": 402,
        "replacement": "    return 999  # fixed",
        "fix_explanation": "wrong value",
    })
    patch = parse_patch_response(reply, lo, hi)
    fixed = apply_line_patch(original, patch["start_line"], patch["end_line"], patch["replacement"])

    old, new = original.splitlines(), fixed.splitlines()
    assert len(new) == len(old)
    assert new[401] == "    return 999  # fixed"
    assert new[:401] == old[:401]
    assert new[402:] == old[402:]


def test_parse_accepts_json_wrapped_in_code_fence_and_chatter():
    reply = 'Sure!\n```json\n{"start_line": 1, "end_line": 1, "replacement": "x"}\n```\nDone.'
    assert parse_patch_response(reply, 1, 5)["replacement"] == "x"


def test_parse_rejects_edit_outside_shown_window():
    reply = json.dumps({"start_line": 1, "end_line": 2, "replacement": "x"})
    with pytest.raises(ValueError, match="outside the lines shown"):
        parse_patch_response(reply, 10, 20)


def test_parse_rejects_non_json_and_missing_fields():
    with pytest.raises(ValueError):
        parse_patch_response("I cannot help with that", 1, 10)
    with pytest.raises(ValueError):
        parse_patch_response(json.dumps({"start_line": 1}), 1, 10)


def test_apply_rejects_range_outside_file():
    with pytest.raises(ValueError):
        apply_line_patch("a\nb\n", 2, 5, "x")


def test_apply_multiline_replacement_and_missing_final_newline():
    assert apply_line_patch("a\nb\nc", 2, 2, "x\ny") == "a\nx\ny\nc"
    # Replacing the last line keeps "no trailing newline" as it was.
    assert apply_line_patch("a\nb", 2, 2, "z") == "a\nz"


def test_apply_preserves_newline_when_replacement_lacks_one():
    assert apply_line_patch("a\nb\nc\n", 2, 2, "B") == "a\nB\nc\n"


def test_make_diff_shows_change_and_handles_no_change():
    diff = make_diff("a\nb\n", "a\nB\n", "m.py")
    assert "-b" in diff and "+B" in diff and "a/m.py" in diff
    assert make_diff("a\n", "a\n", "m.py") == "(no changes)"
