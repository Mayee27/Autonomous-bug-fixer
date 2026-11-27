"""
Node 6: Fix Rewriter
---------------------
Called when tests FAIL.
Reads the test failure output + a diff of the previous fix and writes
a better fix. This is the self-correction loop.
Max 3 attempts total before giving up.

Like the fix writer, it returns a line-range patch. Each new patch is applied
to the ORIGINAL file (not stacked on the failed attempt), so a bad attempt
never poisons the next one and the file can't be truncated.
"""

from config import get_llm
from state import BugFixerState
from tools.github_tools import write_file
from tools.patch_tools import (
    get_window, parse_patch_response, apply_line_patch, make_diff,
)

llm = get_llm()


def fix_rewriter_node(state: BugFixerState) -> BugFixerState:
    """
    INPUT : buggy_file_content (original), fixed_code (last attempt),
            test_output, bug_explanation, fix_attempts
    OUTPUT: fixed_code (updated), fix_explanation (updated)
    """
    attempt = state.get("fix_attempts", 1)
    print("\n" + "="*60)
    print(f"🔄 SELF-CORRECTION: Attempt {attempt + 1}/3")
    print("="*60)

    original = state["buggy_file_content"]
    lo, hi, window = get_window(original, state["bug_line_numbers"])
    previous_diff = make_diff(original, state["fixed_code"], state["buggy_file"])

    prompt = f"""You are fixing a bug, but your previous fix caused test failures.

Original issue: {state['issue_title']}
Bug explanation: {state['bug_explanation']}

Here are lines {lo}-{hi} of the ORIGINAL file (before any fix), each prefixed
with its line number:
```
{window}
```

Your previous attempt, as a diff against the original:
```
{previous_diff}
```

Test failure output:
```
{state['test_output'][:1500]}
```

These tests were ALREADY failing before any change was made. They are unrelated
to this issue, so do NOT try to fix them and do NOT add code just to satisfy them:
{', '.join(state.get('baseline_failures') or []) or 'none'}

Analyze WHY the tests are failing and write an improved fix.
Write a NEW patch against the ORIGINAL lines shown above (not against your previous attempt).

Rules:
1. Fix the ORIGINAL bug AND make the failing tests pass
2. start_line and end_line must be between {lo} and {hi} (inclusive)
3. "replacement" is the new code for that range ONLY, WITHOUT the line-number
   prefixes, keeping the original indentation
4. Don't break any previously passing tests

Respond with ONLY a JSON object:
{{
  "start_line": 12,
  "end_line": 15,
  "replacement": "corrected code replacing lines 12-15",
  "fix_explanation": "what you changed this time and why"
}}"""

    try:
        response = llm.invoke(prompt)
        patch = parse_patch_response(response.content, lo, hi)

        fixed_code = apply_line_patch(
            original, patch["start_line"], patch["end_line"], patch["replacement"]
        )
        fix_explanation = patch["fix_explanation"]

        print(f"  ✅ Rewrite complete (lines {patch['start_line']}-{patch['end_line']}, "
              f"file is {len(fixed_code)} chars)")
        print(f"  💬 {fix_explanation[:120]}...")

        # Write to disk
        write_file(state["repo_local_path"], state["buggy_file"], fixed_code)
        print(f"  💾 Updated fix written to disk")

        return {
            **state,
            "fixed_code": fixed_code,
            "fix_explanation": fix_explanation,
            "fix_attempts": attempt + 1,
        }

    except Exception as e:
        print(f"  ❌ Rewrite failed: {e}")
        return {
            **state,
            "error_message": str(e),
            "fix_attempts": attempt + 1,
        }
