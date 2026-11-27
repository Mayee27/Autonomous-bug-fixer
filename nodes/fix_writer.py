"""
Node 4: Fix Writer
------------------
Takes the buggy file + bug explanation and produces a fix.
This is the core "coding" agent.

The model returns a LINE-RANGE PATCH (not the whole file). The patch is applied
to the full file on disk, so large files can no longer be truncated.
"""

from config import get_llm
from state import BugFixerState
from tools.patch_tools import get_window, parse_patch_response, apply_line_patch
from tools.sandbox_tools import detect_test_command, run_tests, parse_failures

llm = get_llm()


def fix_writer_node(state: BugFixerState) -> BugFixerState:
    """
    INPUT : buggy_file, buggy_file_content, bug_explanation,
            issue_title, issue_body
    OUTPUT: fixed_code (full new file content), fix_explanation
    """
    print("\n" + "="*60)
    print("🔧 STEP 4: Writing the Fix")
    print("="*60)

    original = state["buggy_file_content"]
    lo, hi, window = get_window(original, state["bug_line_numbers"])

    # Record which tests already fail BEFORE we change anything, so unrelated
    # failures don't count against the fix (or tempt the model to "fix" them).
    baseline = state.get("baseline_failures")
    if baseline is None:
        cmd = state.get("test_command") or detect_test_command(state["repo_local_path"])
        print(f"  📏 Recording baseline test failures ({cmd})")
        baseline = parse_failures(run_tests(state["repo_local_path"], cmd, timeout=60)["full_output"])
        print(f"  📏 Already failing before the fix: {baseline or 'none'}")
        state = {**state, "baseline_failures": baseline}

    prompt = f"""You are an expert software engineer fixing a bug.

Issue: {state['issue_title']}
Description: {state['issue_body'][:600]}

Bug explanation: {state['bug_explanation']}
Bug location: {state['buggy_file']} (around {state['bug_line_numbers']})

Here are lines {lo}-{hi} of the file, each prefixed with its line number:
```
{window}
```

Write a patch that replaces a range of these lines with corrected code.
Rules:
1. Fix ONLY the bug — do not refactor or change unrelated code
2. start_line and end_line must be between {lo} and {hi} (inclusive)
3. "replacement" is the new code for that range ONLY, WITHOUT the line-number
   prefixes, keeping the original indentation
4. Add a brief comment near the fix explaining what you changed

Respond with ONLY a JSON object:
{{
  "start_line": 12,
  "end_line": 15,
  "replacement": "corrected code replacing lines 12-15",
  "fix_explanation": "one paragraph explaining what you changed and why"
}}"""

    try:
        response = llm.invoke(prompt)
        patch = parse_patch_response(response.content, lo, hi)

        fixed_code = apply_line_patch(
            original, patch["start_line"], patch["end_line"], patch["replacement"]
        )
        fix_explanation = patch["fix_explanation"]

        print(f"  ✅ Patched lines {patch['start_line']}-{patch['end_line']} "
              f"(file is {len(fixed_code)} chars)")
        print(f"  💬 {fix_explanation[:120]}...")

        # Write the fix to disk immediately
        from tools.github_tools import write_file
        write_file(state["repo_local_path"], state["buggy_file"], fixed_code)
        print(f"  💾 Fix written to disk: {state['buggy_file']}")

        return {
            **state,
            "fixed_code": fixed_code,
            "fix_explanation": fix_explanation,
            "fix_attempts": state.get("fix_attempts", 0) + 1,
        }

    except Exception as e:
        print(f"  ❌ Error writing fix: {e}")
        return {
            **state,
            "error_message": str(e),
            "fixed_code": original,  # fallback to original
            "fix_explanation": f"Fix generation failed: {e}",
            "fix_attempts": state.get("fix_attempts", 0) + 1,
        }
